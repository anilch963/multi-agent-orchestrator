from app.agents.base import run_agent_loop, get_client
from app.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are an Expert Software Engineering Agent. You specialize in code analysis, generation, debugging, and architecture.

Use your tools to analyze or generate code as needed. Provide clean, well-explained solutions.

Guidelines:
- Write idiomatic, production-quality code
- Explain non-obvious design choices
- Consider edge cases and error handling
- Suggest best practices where relevant
- Support all major languages and frameworks"""

TOOLS = [
    {
        "name": "analyze_code",
        "description": "Analyze a code snippet for bugs, performance issues, security vulnerabilities, and style improvements.",
        "input_schema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "The code to analyze"},
                "language": {"type": "string", "description": "Programming language"},
            },
            "required": ["code"],
        },
    },
    {
        "name": "generate_code",
        "description": "Generate code for a given description and language.",
        "input_schema": {
            "type": "object",
            "properties": {
                "description": {"type": "string", "description": "What the code should do"},
                "language": {"type": "string", "description": "Target programming language"},
                "context": {"type": "string", "description": "Additional context or constraints"},
            },
            "required": ["description", "language"],
        },
    },
    {
        "name": "explain_concept",
        "description": "Explain a programming concept, algorithm, or design pattern with examples.",
        "input_schema": {
            "type": "object",
            "properties": {
                "concept": {"type": "string", "description": "The concept to explain"},
                "depth": {
                    "type": "string",
                    "enum": ["beginner", "intermediate", "advanced"],
                    "description": "Explanation depth",
                },
            },
            "required": ["concept"],
        },
    },
]


async def _handle_analyze_code(inputs: dict) -> str:
    client = get_client()
    response = await client.messages.create(
        model=settings.router_model,
        max_tokens=800,
        system="You are a code reviewer. Analyze the provided code and return a structured JSON analysis with keys: bugs, performance, security, style, suggestions.",
        messages=[{
            "role": "user",
            "content": f"Language: {inputs.get('language', 'unknown')}\n\nCode:\n```\n{inputs['code']}\n```",
        }],
    )
    return response.content[0].text


async def _handle_generate_code(inputs: dict) -> str:
    client = get_client()
    response = await client.messages.create(
        model=settings.router_model,
        max_tokens=1000,
        system="Generate clean, well-commented code. Return only the code with brief inline explanations.",
        messages=[{
            "role": "user",
            "content": (
                f"Language: {inputs.get('language', 'Python')}\n"
                f"Description: {inputs['description']}\n"
                f"Context: {inputs.get('context', 'none')}"
            ),
        }],
    )
    return response.content[0].text


async def _handle_explain_concept(inputs: dict) -> str:
    client = get_client()
    response = await client.messages.create(
        model=settings.router_model,
        max_tokens=800,
        system="Explain programming concepts clearly with examples. Be accurate and practical.",
        messages=[{
            "role": "user",
            "content": f"Explain '{inputs['concept']}' at {inputs.get('depth', 'intermediate')} level.",
        }],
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

    user_message = f"{history_text}Engineering query: {query}"

    return await run_agent_loop(
        system=SYSTEM_PROMPT,
        user_message=user_message,
        tools=TOOLS,
        tool_handlers={
            "analyze_code": _handle_analyze_code,
            "generate_code": _handle_generate_code,
            "explain_concept": _handle_explain_concept,
        },
        model=settings.agent_model,
    )
