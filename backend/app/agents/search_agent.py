import json
from app.agents.base import run_agent_loop, get_client
from app.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are a Research Specialist Agent. Your role is to find accurate, up-to-date information on any topic.

Use the web_search tool to look up information relevant to the user's query. You may call it multiple times with different queries to gather comprehensive results. After gathering information, synthesize a clear, well-structured response.

Guidelines:
- Search for multiple angles of complex topics
- Cite sources where possible
- Distinguish facts from speculation
- Keep responses focused and informative"""

TOOLS = [
    {
        "name": "web_search",
        "description": "Search the web for current information on a topic. Returns relevant snippets and sources.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to look up",
                }
            },
            "required": ["query"],
        },
    }
]


async def _handle_web_search(inputs: dict) -> str:
    """
    Mock web search. In production, replace with Tavily, SerpAPI, or Brave Search.
    Uses Claude Haiku to generate realistic search result summaries for demonstration.
    """
    query = inputs.get("query", "")
    client = get_client()

    response = await client.messages.create(
        model=settings.router_model,
        max_tokens=600,
        system=(
            "Simulate realistic web search results for the given query. "
            "Return 3-4 search result snippets with realistic titles, URLs, and brief summaries. "
            "Format as JSON: {\"results\": [{\"title\": ..., \"url\": ..., \"snippet\": ...}]}. "
            "Make the content accurate and informative."
        ),
        messages=[{"role": "user", "content": f"Search query: {query}"}],
    )

    return response.content[0].text


async def run(query: str, history: list[dict]) -> tuple[str, list[str]]:
    history_text = ""
    if history:
        recent = history[-4:]
        history_text = "\n".join(
            f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content'][:200]}"
            for m in recent
        )
        history_text = f"\n\nConversation context:\n{history_text}\n"

    user_message = f"{history_text}Query to research: {query}"

    return await run_agent_loop(
        system=SYSTEM_PROMPT,
        user_message=user_message,
        tools=TOOLS,
        tool_handlers={"web_search": _handle_web_search},
        model=settings.agent_model,
    )
