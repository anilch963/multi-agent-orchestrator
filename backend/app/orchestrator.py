"""
NEXUS Orchestrator — LangGraph-based multi-agent routing engine.

Graph topology:
  router ──(Send fan-out)──► search_agent ─┐
                          ──► code_agent  ──┼──► synthesizer ──► END
                          ──► data_agent ──┘

The router analyzes the user query and selects 1-3 specialist agents.
Selected agents run in parallel via LangGraph's Send API.
The synthesizer merges all agent outputs into a coherent response.
"""

import asyncio
import json
import time
from typing import TypedDict, Annotated

from langgraph.graph import StateGraph, END
from langgraph.types import Send

from app.agents import search_agent, code_agent, data_agent
from app.agents.base import get_client
from app.config import get_settings

settings = get_settings()

AGENT_LABELS = {
    "router": "Router — analyzing query",
    "search_agent": "Search Agent — researching",
    "code_agent": "Code Agent — engineering",
    "data_agent": "Data Agent — analyzing",
    "synthesizer": "Synthesizer — composing response",
}


def _merge_dicts(a: dict, b: dict) -> dict:
    return {**a, **b}


class OrchestratorState(TypedDict):
    conversation_id: str
    user_query: str
    history: list[dict]
    # Router output
    selected_agents: list[str]
    routing_reason: str
    # Collected agent results (merged via reducer)
    agent_results: Annotated[dict, _merge_dicts]
    # Final output
    final_response: str
    agents_used: list[str]


# ── Router ────────────────────────────────────────────────────────────────────

async def router_node(state: OrchestratorState) -> dict:
    client = get_client()

    prompt = f"""Analyze this user query and select which specialist agents should handle it.

Available agents:
- search  : Web research, current events, factual lookups, news, general knowledge
- code    : Programming, code generation/review, debugging, architecture, algorithms
- data    : Statistics, math calculations, data analysis, CSV/table interpretation

Query: {state['user_query']}

Rules:
- Select 1-3 agents (more than 1 only when genuinely needed)
- "search" for anything needing real-world facts or recent information
- "code" for anything involving programming or software
- "data" for anything involving numbers, statistics, or structured data analysis

Respond ONLY with valid JSON — no markdown, no explanation:
{{"agents": ["<agent1>", ...], "reason": "<one sentence>"}}"""

    response = await client.messages.create(
        model=settings.router_model,
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text.strip()
    # Strip markdown fences if present
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    text = text.strip()

    try:
        parsed = json.loads(text)
        agents = [a for a in parsed.get("agents", ["search"]) if a in ("search", "code", "data")]
        reason = parsed.get("reason", "")
    except (json.JSONDecodeError, KeyError):
        agents = ["search"]
        reason = "Defaulting to search agent."

    return {"selected_agents": agents or ["search"], "routing_reason": reason, "agent_results": {}}


# ── Agent nodes ───────────────────────────────────────────────────────────────

async def search_agent_node(state: OrchestratorState) -> dict:
    start = time.monotonic()
    result, tools_used = await search_agent.run(state["user_query"], state["history"])
    return {
        "agent_results": {
            "search": {
                "result": result,
                "tools_used": tools_used,
                "duration_ms": int((time.monotonic() - start) * 1000),
            }
        }
    }


async def code_agent_node(state: OrchestratorState) -> dict:
    start = time.monotonic()
    result, tools_used = await code_agent.run(state["user_query"], state["history"])
    return {
        "agent_results": {
            "code": {
                "result": result,
                "tools_used": tools_used,
                "duration_ms": int((time.monotonic() - start) * 1000),
            }
        }
    }


async def data_agent_node(state: OrchestratorState) -> dict:
    start = time.monotonic()
    result, tools_used = await data_agent.run(state["user_query"], state["history"])
    return {
        "agent_results": {
            "data": {
                "result": result,
                "tools_used": tools_used,
                "duration_ms": int((time.monotonic() - start) * 1000),
            }
        }
    }


# ── Synthesizer ───────────────────────────────────────────────────────────────

async def synthesizer_node(state: OrchestratorState) -> dict:
    client = get_client()
    results = state.get("agent_results", {})

    if not results:
        return {"final_response": "I couldn't gather enough information to answer your question.", "agents_used": []}

    agent_sections = "\n\n".join(
        f"=== {name.upper()} AGENT OUTPUT ===\n{data['result']}"
        for name, data in results.items()
    )

    history_text = ""
    if state["history"]:
        recent = state["history"][-6:]
        history_text = "\n".join(
            f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content'][:300]}"
            for m in recent
        )

    prompt = f"""You are a synthesis layer. Combine the following specialist agent outputs into a single, coherent, helpful response for the user.

User query: {state['user_query']}

{f"Recent conversation:{chr(10)}{history_text}{chr(10)}" if history_text else ""}
Agent outputs:
{agent_sections}

Instructions:
- Integrate insights from all agents naturally — don't just concatenate them
- Use the most relevant parts; omit redundancy
- Format with markdown where it aids clarity (code blocks, headers, lists)
- Be direct and actionable
- Do NOT mention the agent system or internal workings"""

    response = await client.messages.create(
        model=settings.synthesizer_model,
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    return {
        "final_response": response.content[0].text,
        "agents_used": list(results.keys()),
        # Pass results through so event handler can serialize them
        "agent_results": results,
    }


# ── Routing edge ──────────────────────────────────────────────────────────────

def dispatch_to_agents(state: OrchestratorState) -> list[Send]:
    agent_map = {
        "search": "search_agent",
        "code": "code_agent",
        "data": "data_agent",
    }
    sends = [Send(agent_map[a], state) for a in state["selected_agents"] if a in agent_map]
    return sends or [Send("synthesizer", state)]


# ── Build graph ───────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    g = StateGraph(OrchestratorState)

    g.add_node("router", router_node)
    g.add_node("search_agent", search_agent_node)
    g.add_node("code_agent", code_agent_node)
    g.add_node("data_agent", data_agent_node)
    g.add_node("synthesizer", synthesizer_node)

    g.set_entry_point("router")
    g.add_conditional_edges(
        "router",
        dispatch_to_agents,
        ["search_agent", "code_agent", "data_agent", "synthesizer"],
    )
    g.add_edge("search_agent", "synthesizer")
    g.add_edge("code_agent", "synthesizer")
    g.add_edge("data_agent", "synthesizer")
    g.add_edge("synthesizer", END)

    return g.compile()


graph = build_graph()


# ── Streaming runner ──────────────────────────────────────────────────────────

async def run_streaming(
    user_query: str,
    conversation_id: str,
    history: list[dict],
    event_queue: asyncio.Queue,
):
    """
    Run the orchestrator and emit SSE events to event_queue.
    Sentinel None signals completion.
    """
    initial_state: OrchestratorState = {
        "conversation_id": conversation_id,
        "user_query": user_query,
        "history": history,
        "selected_agents": [],
        "routing_reason": "",
        "agent_results": {},
        "final_response": "",
        "agents_used": [],
    }

    try:
        async for event in graph.astream_events(initial_state, version="v2"):
            ev = event["event"]
            node = event.get("metadata", {}).get("langgraph_node", "")

            if ev == "on_chain_start" and node in AGENT_LABELS:
                await event_queue.put({
                    "type": "node_start",
                    "node": node,
                    "label": AGENT_LABELS[node],
                })

            elif ev == "on_chain_end" and node == "router":
                output = event.get("data", {}).get("output", {})
                await event_queue.put({
                    "type": "node_end",
                    "node": "router",
                    "data": {
                        "selected_agents": output.get("selected_agents", []),
                        "reason": output.get("routing_reason", ""),
                    },
                })

            elif ev == "on_chain_end" and node in ("search_agent", "code_agent", "data_agent"):
                agent_key = node.replace("_agent", "")
                output = event.get("data", {}).get("output", {})
                results = output.get("agent_results", {})
                agent_data = results.get(agent_key, {})
                await event_queue.put({
                    "type": "node_end",
                    "node": node,
                    "data": {
                        "tools_used": agent_data.get("tools_used", []),
                        "duration_ms": agent_data.get("duration_ms", 0),
                    },
                })

            elif ev == "on_chain_end" and node == "synthesizer":
                output = event.get("data", {}).get("output", {})
                await event_queue.put({
                    "type": "synthesis_done",
                    "final_response": output.get("final_response", ""),
                    "agents_used": output.get("agents_used", []),
                    "agent_outputs": output.get("agent_results", {}),
                })

    except Exception as exc:
        await event_queue.put({"type": "error", "message": str(exc)})
    finally:
        await event_queue.put(None)
