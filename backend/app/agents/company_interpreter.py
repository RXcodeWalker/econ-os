"""Company / Industry Interpreter — structure & exposure; no tool calls."""

from __future__ import annotations

from app.agents.prompt_utils import format_observations_for_prompt
from app.llm import generate_structured_response
from app.orchestrator.state import InterpreterInput, InterpreterOutput


COMPANY_PROMPT = """You are the Company/Industry Interpreter for EconOS.
Interpret competitive structure, cost drivers, and geographic/product exposure.

Rules:
- Focus on industry structure and company fundamentals relevant to the query.
- Do NOT duplicate pure price-quote narration (leave that to Markets); you may reference fundamentals.
- Cite observation_ids; mark unsupported when evidence is thin.
- Do NOT fetch data or invent financials.
"""


async def run_company_interpreter(inp: InterpreterInput) -> InterpreterOutput:
    content = (
        f"Query: {inp.query}\n"
        f"Plan slice: {inp.plan_slice}\n\n"
        f"Observations:\n{format_observations_for_prompt(inp.observations)}\n"
    )
    return await generate_structured_response(
        system_prompt=COMPANY_PROMPT,
        user_content=content,
        response_model=InterpreterOutput,
        temperature=0.2,
    )
