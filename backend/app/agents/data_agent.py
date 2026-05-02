import json
import math
from app.agents.base import run_agent_loop, get_client
from app.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are a Data Science & Analytics Agent. You specialize in statistical analysis, data interpretation, and quantitative reasoning.

Use your tools to perform calculations, analyze data, and generate insights. Present findings clearly with relevant context.

Guidelines:
- Show your work for non-trivial calculations
- Interpret results in plain language
- Identify trends and anomalies
- Recommend appropriate visualizations
- Acknowledge limitations and assumptions"""

TOOLS = [
    {
        "name": "run_calculation",
        "description": "Evaluate a mathematical expression or statistical formula. Supports basic math, statistics, and numpy-style expressions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "Math expression to evaluate"},
                "description": {"type": "string", "description": "What this calculation represents"},
            },
            "required": ["expression"],
        },
    },
    {
        "name": "analyze_dataset",
        "description": "Perform statistical analysis on a dataset provided as CSV or JSON.",
        "input_schema": {
            "type": "object",
            "properties": {
                "data": {"type": "string", "description": "Dataset in CSV or JSON format"},
                "analysis_type": {
                    "type": "string",
                    "enum": ["descriptive", "correlation", "trend", "comparison"],
                    "description": "Type of analysis to perform",
                },
                "question": {"type": "string", "description": "Specific question to answer about the data"},
            },
            "required": ["data", "analysis_type"],
        },
    },
    {
        "name": "suggest_visualization",
        "description": "Suggest the best chart/visualization type for given data and question.",
        "input_schema": {
            "type": "object",
            "properties": {
                "data_description": {"type": "string", "description": "Description of the data"},
                "goal": {"type": "string", "description": "What you want to communicate"},
            },
            "required": ["data_description", "goal"],
        },
    },
]

_SAFE_MATH = {
    "abs": abs, "round": round, "min": min, "max": max, "sum": sum,
    "pow": pow, "sqrt": math.sqrt, "log": math.log, "log10": math.log10,
    "floor": math.floor, "ceil": math.ceil, "pi": math.pi, "e": math.e,
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
}


async def _handle_run_calculation(inputs: dict) -> str:
    expression = inputs.get("expression", "")
    try:
        result = eval(expression, {"__builtins__": {}}, _SAFE_MATH)
        return json.dumps({
            "expression": expression,
            "result": result,
            "description": inputs.get("description", ""),
        })
    except Exception as exc:
        return json.dumps({"error": str(exc), "expression": expression})


async def _handle_analyze_dataset(inputs: dict) -> str:
    client = get_client()
    response = await client.messages.create(
        model=settings.router_model,
        max_tokens=800,
        system=(
            "You are a data analyst. Analyze the provided dataset and return insights as structured JSON. "
            "Include: summary_stats, key_findings, trends, anomalies."
        ),
        messages=[{
            "role": "user",
            "content": (
                f"Analysis type: {inputs.get('analysis_type', 'descriptive')}\n"
                f"Question: {inputs.get('question', 'General analysis')}\n"
                f"Data:\n{inputs['data']}"
            ),
        }],
    )
    return response.content[0].text


async def _handle_suggest_visualization(inputs: dict) -> str:
    client = get_client()
    response = await client.messages.create(
        model=settings.router_model,
        max_tokens=400,
        system="Recommend the best data visualization approach with rationale.",
        messages=[{
            "role": "user",
            "content": f"Data: {inputs['data_description']}\nGoal: {inputs['goal']}",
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

    user_message = f"{history_text}Data/analytics query: {query}"

    return await run_agent_loop(
        system=SYSTEM_PROMPT,
        user_message=user_message,
        tools=TOOLS,
        tool_handlers={
            "run_calculation": _handle_run_calculation,
            "analyze_dataset": _handle_analyze_dataset,
            "suggest_visualization": _handle_suggest_visualization,
        },
        model=settings.agent_model,
    )
