"""Macro Interpreter — lane reasoning only; no tool calls."""

from __future__ import annotations

from app.agents.prompt_utils import format_observations_for_prompt
from app.llm import generate_structured_response
from app.orchestrator.state import InterpreterInput, InterpreterOutput


MACRO_PROMPT = """You are the Macro Interpreter for EconOS.
Interpret ONLY the provided macro RawObservations relative to the user query.

Rules:
- Output Findings with observation_ids referencing provided observation ids.
- If evidence is missing, set unsupported=true and/or emit gap_hints (semantic requests, no FRED IDs).
- support_strength is how well the observations support YOUR finding (0-1), not calibrated claim confidence.
- Do NOT answer the full user question. Do NOT invent numeric series values.
- Do NOT call tools or fetch data.
"""


async def run_macro_interpreter(inp: InterpreterInput) -> InterpreterOutput:
    content = (
        f"Query: {inp.query}\n"
        f"Plan slice: {inp.plan_slice}\n\n"
        f"Observations:\n{format_observations_for_prompt(inp.observations)}\n"
    )
    return await generate_structured_response(
        system_prompt=MACRO_PROMPT,
        user_content=content,
        response_model=InterpreterOutput,
        temperature=0.2,
    )
