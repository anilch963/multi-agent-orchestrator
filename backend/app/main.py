import asyncio
import json
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.db.session import get_db
from app.db.init_db import init_db
from app.models.database import Conversation, Message
from app.models.schemas import (
    ChatRequest,
    ConversationResponse,
    ConversationSummary,
    CreateConversationRequest,
    MessageResponse,
)
from app.orchestrator import run_streaming

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="NEXUS Multi-Agent Orchestrator", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


# ── Conversations ─────────────────────────────────────────────────────────────

@app.post("/api/conversations", response_model=ConversationResponse)
async def create_conversation(
    body: CreateConversationRequest,
    db: AsyncSession = Depends(get_db),
):
    convo = Conversation(title=body.title)
    db.add(convo)
    await db.commit()
    await db.refresh(convo)
    return convo


@app.get("/api/conversations", response_model=list[ConversationSummary])
async def list_conversations(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(
            Conversation.id,
            Conversation.title,
            Conversation.created_at,
            Conversation.updated_at,
            func.count(Message.id).label("message_count"),
        )
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc())
        .limit(50)
    )
    rows = result.all()
    return [
        ConversationSummary(
            id=r.id,
            title=r.title,
            created_at=r.created_at,
            updated_at=r.updated_at,
            message_count=r.message_count,
        )
        for r in rows
    ]


@app.get("/api/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(conversation_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id)
    )
    convo = result.scalar_one_or_none()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return convo


@app.delete("/api/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    convo = result.scalar_one_or_none()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.delete(convo)
    await db.commit()


# ── Chat (SSE streaming) ──────────────────────────────────────────────────────

@app.post("/api/chat")
async def chat(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    # Create conversation if needed
    if request.conversation_id:
        result = await db.execute(
            select(Conversation).where(Conversation.id == request.conversation_id)
        )
        convo = result.scalar_one_or_none()
        if not convo:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        # Auto-title from first message
        title = request.message[:60] + ("..." if len(request.message) > 60 else "")
        convo = Conversation(title=title)
        db.add(convo)
        await db.commit()
        await db.refresh(convo)

    # Save user message
    user_msg = Message(
        conversation_id=convo.id,
        role="user",
        content=request.message,
    )
    db.add(user_msg)
    await db.commit()

    # Fetch conversation history (last 20 messages for context)
    hist_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == convo.id)
        .order_by(Message.created_at.desc())
        .limit(20)
    )
    history_msgs = list(reversed(hist_result.scalars().all()))
    history = [{"role": m.role, "content": m.content} for m in history_msgs]

    # Capture final state to persist after stream
    final_state: dict = {}
    event_queue: asyncio.Queue = asyncio.Queue()

    async def run_bg():
        await run_streaming(
            user_query=request.message,
            conversation_id=str(convo.id),
            history=history[:-1],  # exclude the just-added user message
            event_queue=event_queue,
        )

    task = asyncio.create_task(run_bg())

    async def event_generator():
        # Send conversation_id first so client knows which conversation was created
        yield {
            "data": json.dumps({
                "type": "init",
                "conversation_id": str(convo.id),
            })
        }

        while True:
            event = await event_queue.get()
            if event is None:
                break

            if event.get("type") == "synthesis_done":
                final_state.update(event)
                # Stream the final response as text chunks for live feel
                text = event.get("final_response", "")
                words = text.split(" ")
                chunk_size = 5
                for i in range(0, len(words), chunk_size):
                    chunk = " ".join(words[i : i + chunk_size])
                    if i + chunk_size < len(words):
                        chunk += " "
                    yield {"data": json.dumps({"type": "text_chunk", "content": chunk})}
                    await asyncio.sleep(0.02)
            elif event.get("type") == "error":
                yield {"data": json.dumps(event)}
                break
            else:
                yield {"data": json.dumps(event)}

        # Persist assistant message
        if final_state:
            from app.db.session import AsyncSessionLocal
            async with AsyncSessionLocal() as write_session:
                assistant_msg = Message(
                    conversation_id=convo.id,
                    role="assistant",
                    content=final_state.get("final_response", ""),
                    agents_used=final_state.get("agents_used", []),
                    agent_outputs=final_state.get("agent_outputs", {}),
                )
                write_session.add(assistant_msg)
                await write_session.commit()
                await write_session.refresh(assistant_msg)

                yield {
                    "data": json.dumps({
                        "type": "done",
                        "conversation_id": str(convo.id),
                        "message_id": str(assistant_msg.id),
                        "agents_used": final_state.get("agents_used", []),
                        "agent_outputs": _serialize_outputs(final_state.get("agent_outputs", {})),
                    })
                }
        else:
            yield {"data": json.dumps({"type": "done", "conversation_id": str(convo.id)})}

        yield {"data": "[DONE]"}

    return EventSourceResponse(event_generator())


def _serialize_outputs(outputs: dict) -> dict:
    """Strip large result text to keep payload small."""
    result = {}
    for k, v in outputs.items():
        if isinstance(v, dict):
            result[k] = {
                "tools_used": v.get("tools_used", []),
                "duration_ms": v.get("duration_ms", 0),
            }
    return result
