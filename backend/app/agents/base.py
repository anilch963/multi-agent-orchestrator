import time
import json
import anthropic
from app.config import get_settings

settings = get_settings()
_client: anthropic.AsyncAnthropic | None = None


def get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


def tool_result_block(tool_use_id: str, content: str) -> dict:
    return {
        "type": "tool_result",
        "tool_use_id": tool_use_id,
        "content": content,
    }


async def run_agent_loop(
    system: str,
    user_message: str,
    tools: list[dict],
    tool_handlers: dict,
    model: str,
    max_iterations: int = 5,
) -> tuple[str, list[str]]:
    """Run a ReAct agent loop with tool use. Returns (final_text, tools_used)."""
    client = get_client()
    messages = [{"role": "user", "content": user_message}]
    tools_used: list[str] = []
    start = time.monotonic()

    for _ in range(max_iterations):
        response = await client.messages.create(
            model=model,
            max_tokens=2048,
            system=system,
            tools=tools,
            messages=messages,
        )

        # Collect assistant message
        assistant_content = []
        for block in response.content:
            if block.type == "text":
                assistant_content.append({"type": "text", "text": block.text})
            elif block.type == "tool_use":
                assistant_content.append({
                    "type": "tool_use",
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                })

        messages.append({"role": "assistant", "content": assistant_content})

        if response.stop_reason == "end_turn":
            final_text = next(
                (b["text"] for b in assistant_content if b["type"] == "text"), ""
            )
            return final_text, tools_used

        # Process tool calls
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                tools_used.append(block.name)
                handler = tool_handlers.get(block.name)
                if handler:
                    result = await handler(block.input)
                else:
                    result = f"Tool '{block.name}' not found."
                tool_results.append(tool_result_block(block.id, str(result)))

        if tool_results:
            messages.append({"role": "user", "content": tool_results})

    # Fallback: return last text output
    for block in response.content:
        if block.type == "text":
            return block.text, tools_used
    return "Agent did not produce a response.", tools_used
