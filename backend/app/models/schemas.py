from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID


class AgentResult(BaseModel):
    agent_name: str
    result: str
    tools_used: list[str] = []
    duration_ms: int = 0


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    agents_used: list[str] = []
    agent_outputs: dict = {}
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse] = []

    class Config:
        from_attributes = True


class ConversationSummary(BaseModel):
    id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    conversation_id: UUID | None = None
    message: str = Field(..., min_length=1, max_length=10000)


class CreateConversationRequest(BaseModel):
    title: str | None = None


# SSE event payloads
class NodeStartEvent(BaseModel):
    type: str = "node_start"
    node: str
    label: str


class NodeEndEvent(BaseModel):
    type: str = "node_end"
    node: str
    data: dict = {}


class TextChunkEvent(BaseModel):
    type: str = "text_chunk"
    content: str


class DoneEvent(BaseModel):
    type: str = "done"
    conversation_id: str
    message_id: str
    agents_used: list[str]
    agent_outputs: dict


class ErrorEvent(BaseModel):
    type: str = "error"
    message: str
