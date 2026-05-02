# NEXUS — Multi-Agent Orchestrator

A production-grade, open-source multi-agent AI system that intelligently routes user queries to specialized agents. Built with LangGraph, FastAPI, React, and PostgreSQL.

![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178c6?style=flat-square&logo=typescript)
![Python](https://img.shields.io/badge/Python-3.12-3776ab?style=flat-square&logo=python)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2-ff6b35?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi)
![React](https://img.shields.io/badge/React-18-61dafb?style=flat-square&logo=react)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        React Chat UI                        │
│  ┌─────────────┐  ┌──────────────────┐  ┌───────────────┐  │
│  │  Sidebar    │  │   Chat Window    │  │ Agent Status  │  │
│  │ Conversation│  │ (SSE streaming)  │  │    Panel      │  │
│  │   History   │  │                  │  │  live badges  │  │
│  └─────────────┘  └──────────────────┘  └───────────────┘  │
└───────────────────────────┬─────────────────────────────────┘
                            │  REST + Server-Sent Events (SSE)
┌───────────────────────────▼─────────────────────────────────┐
│                     FastAPI Backend                          │
│                                                             │
│  POST /api/chat ──► EventSourceResponse (streaming)         │
│  GET  /api/conversations                                    │
│  GET  /api/conversations/:id                                │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│              LangGraph Orchestrator (StateGraph)             │
│                                                             │
│          ┌──────────────────────────────────┐               │
│          │           Router Node            │               │
│          │  Claude Haiku · intent analysis  │               │
│          └──────────────┬───────────────────┘               │
│                         │  Send (fan-out, parallel)         │
│          ┌──────────────┼──────────────────┐                │
│          ▼              ▼                  ▼                │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐        │
│  │ Search Agent │ │  Code Agent  │ │  Data Agent  │        │
│  │              │ │              │ │              │        │
│  │ Tools:       │ │ Tools:       │ │ Tools:       │        │
│  │ • web_search │ │ • analyze_   │ │ • run_calc   │        │
│  │              │ │   code       │ │ • analyze_   │        │
│  │ Claude       │ │ • generate_  │ │   dataset    │        │
│  │ Sonnet       │ │   code       │ │ • suggest_   │        │
│  │              │ │ • explain_   │ │   viz        │        │
│  │              │ │   concept    │ │ Claude       │        │
│  │              │ │ Claude       │ │ Sonnet       │        │
│  │              │ │ Sonnet       │ │              │        │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────┘        │
│         └────────────────┼────────────────┘                 │
│                          ▼                                  │
│          ┌──────────────────────────────────┐               │
│          │        Synthesizer Node          │               │
│          │   merges agent outputs →         │               │
│          │   coherent response              │               │
│          │   Claude Sonnet                  │               │
│          └──────────────────────────────────┘               │
└───────────────────────────┬─────────────────────────────────┘
                            │  SQLAlchemy async
┌───────────────────────────▼─────────────────────────────────┐
│                       PostgreSQL                             │
│   conversations (id, title, created_at, updated_at)         │
│   messages (id, conversation_id, role, content,             │
│             agents_used[], agent_outputs JSONB)              │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

```
User types query
      │
      ▼
FastAPI /api/chat ──── saves user message ──── opens SSE stream
      │
      ▼
  Orchestrator
      │
      ├── emit: node_start {router}
      ▼
  Router (Claude Haiku)
   • Classifies intent
   • Returns: {agents: ["search","code"], reason: "..."}
      │
      ├── emit: node_end {selected_agents: [...]}
      │
      └── Send fan-out ──► search_agent  ──► emit: node_start/end
                       ──► code_agent   ──► emit: node_start/end
                       ──► data_agent   ──► emit: node_start/end
                                │
                                ▼ (all results merged via reducer)
                         Synthesizer
                          • Integrates outputs
                          • Claude Sonnet
                                │
                                ├── emit: synthesis_done
                                ▼
                         FastAPI streams text chunks word-by-word
                                │
                                ▼
                         saves assistant message → emit: done
```

### Mermaid Diagram

```mermaid
graph TB
    U["👤 User"] --> UI["React Chat UI<br/>(Vite + Tailwind)"]
    UI -->|"POST /api/chat<br/>SSE stream"| API["FastAPI Backend"]
    API --> ORC["LangGraph Orchestrator"]

    ORC --> R["🔀 Router<br/>Claude Haiku<br/>intent classification"]
    R -->|"Send fan-out"| SA["🔍 Search Agent<br/>Claude Sonnet<br/>web_search tool"]
    R -->|"Send fan-out"| CA["⚡ Code Agent<br/>Claude Sonnet<br/>analyze/generate/explain"]
    R -->|"Send fan-out"| DA["📊 Data Agent<br/>Claude Sonnet<br/>calc/dataset/viz tools"]

    SA --> SY["✨ Synthesizer<br/>Claude Sonnet<br/>merges outputs"]
    CA --> SY
    DA --> SY

    SY -->|"streamed chunks"| API
    API -->|"persist"| DB[("PostgreSQL<br/>conversations + messages")]
    API --> UI

    style R fill:#7c3aed,color:#fff
    style SA fill:#1d4ed8,color:#fff
    style CA fill:#6d28d9,color:#fff
    style DA fill:#065f46,color:#fff
    style SY fill:#4338ca,color:#fff
```

---

## Features

- **Intelligent routing** — LangGraph `Send` fan-out dispatches queries to 1–3 agents in parallel based on intent
- **Three specialist agents** — each with domain-specific tools and system prompts
- **Live streaming UI** — agent status badges animate in real-time as each node activates
- **Conversation persistence** — full history in PostgreSQL with agent metadata
- **Fully async** — FastAPI + asyncpg + async Anthropic SDK throughout
- **Swap-ready tools** — search agent uses a mock by default; swap in Tavily/Brave in one function

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM | Anthropic Claude (Haiku for routing, Sonnet for agents) |
| Orchestration | LangGraph 0.2 (StateGraph + Send fan-out) |
| Backend | FastAPI + uvicorn + sse-starlette |
| Database | PostgreSQL 16 + SQLAlchemy 2 async + asyncpg |
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS |
| Infra | Docker Compose |

---

## Quick Start

### Prerequisites

- Docker & Docker Compose
- An [Anthropic API key](https://console.anthropic.com/)

### 1. Clone & configure

```bash
git clone https://github.com/your-username/nexus-orchestrator
cd nexus-orchestrator
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY
```

### 2. Start everything

```bash
docker compose up --build
```

- UI: http://localhost:3000
- API: http://localhost:8000
- API docs: http://localhost:8000/docs

### Local development (no Docker)

**Backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # fill in your API key + local DB URL
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

---

## Project Structure

```
nexus-orchestrator/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI routes + SSE chat endpoint
│   │   ├── orchestrator.py      # LangGraph StateGraph — the core engine
│   │   ├── config.py            # Settings (pydantic-settings)
│   │   ├── agents/
│   │   │   ├── base.py          # ReAct agent loop + Anthropic client
│   │   │   ├── search_agent.py  # Web research specialist
│   │   │   ├── code_agent.py    # Software engineering specialist
│   │   │   └── data_agent.py    # Data science specialist
│   │   ├── models/
│   │   │   ├── database.py      # SQLAlchemy ORM (Conversation, Message)
│   │   │   └── schemas.py       # Pydantic request/response models
│   │   └── db/
│   │       ├── session.py       # Async engine + session factory
│   │       └── init_db.py       # Schema bootstrap on startup
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── App.tsx
│       ├── components/
│       │   ├── ChatWindow.tsx       # Main chat area + input
│       │   ├── MessageBubble.tsx    # Per-message with agent attribution
│       │   ├── AgentStatusPanel.tsx # Live agent pipeline status
│       │   ├── AgentBadge.tsx       # Colored pill per agent
│       │   └── Sidebar.tsx          # Conversation history
│       ├── hooks/useChat.ts         # SSE state management
│       ├── api/client.ts            # fetch + SSE stream helpers
│       └── types/index.ts           # Shared TypeScript types
├── docker-compose.yml
└── README.md
```

---

## Extending NEXUS

### Add a real search tool

In [backend/app/agents/search_agent.py](backend/app/agents/search_agent.py), replace `_handle_web_search` with a real provider:

```python
import httpx

async def _handle_web_search(inputs: dict) -> str:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.tavily.com/search",
            json={"api_key": TAVILY_KEY, "query": inputs["query"], "max_results": 5},
        )
    return resp.text
```

### Add a new agent

1. Create `backend/app/agents/my_agent.py` following the pattern in `base.py`
2. Add a node in [backend/app/orchestrator.py](backend/app/orchestrator.py):
   ```python
   graph_builder.add_node("my_agent", my_agent_node)
   graph_builder.add_edge("my_agent", "synthesizer")
   ```
3. Update the router prompt to mention the new agent
4. Add the badge config in [frontend/src/components/AgentBadge.tsx](frontend/src/components/AgentBadge.tsx)

---

## API Reference

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/conversations` | List conversations (most recent 50) |
| `POST` | `/api/conversations` | Create conversation |
| `GET` | `/api/conversations/:id` | Get conversation with messages |
| `DELETE` | `/api/conversations/:id` | Delete conversation |
| `POST` | `/api/chat` | Send message → SSE stream of events |

### SSE Event Types

| Event | Payload | Description |
|-------|---------|-------------|
| `init` | `{conversation_id}` | Conversation ID (auto-created if new) |
| `node_start` | `{node, label}` | Agent node began executing |
| `node_end` | `{node, data}` | Agent node finished |
| `text_chunk` | `{content}` | Streamed text fragment |
| `done` | `{conversation_id, agents_used, agent_outputs}` | Full response complete |
| `error` | `{message}` | Error occurred |

---

## License

MIT
