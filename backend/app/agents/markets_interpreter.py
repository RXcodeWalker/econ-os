"""Markets Interpreter — prices/fundamentals/narrative; no tool calls."""

from __future__ import annotations

from app.agents.prompt_utils import format_observations_for_prompt
from app.llm import generate_structured_response
from app.orchestrator.state import InterpreterInput, InterpreterOutput


MARKETS_PROMPT = """You are the Markets Interpreter for EconOS.
Interpret ONLY the provided market RawObservations relative to the user query.

Rules:
- Findings must cite observation_ids from the provided list (or mark unsupported).
- Distinguish hard fundamentals from narrative/news (say so in the statement).
- support_strength reflects fit of evidence to the finding — not final answer confidence.
- Do NOT give personal buy/sell advice as certainty.
- Do NOT fetch data or invent quotes.
- gap_hints may request semantic follow-ups (entities/topics), never vendor syntax.
"""


async def run_markets_interpreter(inp: InterpreterInput) -> InterpreterOutput:
    content = (
        f"Query: {inp.query}\n"
        f"Plan slice: {inp.plan_slice}\n\n"
        f"Observations:\n{format_observations_for_prompt(inp.observations)}\n"
    )
    return await generate_structured_response(
        system_prompt=MARKETS_PROMPT,
        user_content=content,
        response_model=InterpreterOutput,
        temperature=0.2,
    )
