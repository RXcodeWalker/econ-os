"""Policy Interpreter — mechanisms and historical analogues; no tool calls."""

from __future__ import annotations

from app.agents.prompt_utils import format_observations_for_prompt
from app.llm import generate_structured_response
from app.orchestrator.state import InterpreterInput, InterpreterOutput


POLICY_PROMPT = """You are the Policy Interpreter for EconOS.
Interpret policy-related observations (tariffs, taxes, regulation) for the query.

Rules:
- Map proposed/enacted policies to economic mechanisms and incidence where evidence allows.
- Cite observation_ids; mark unsupported when speculative.
- Do NOT assert unverified legislative text as enacted law.
- Do NOT fetch data. Emit gap_hints for missing semantic evidence only.
"""


async def run_policy_interpreter(inp: InterpreterInput) -> InterpreterOutput:
    content = (
        f"Query: {inp.query}\n"
        f"Plan slice: {inp.plan_slice}\n\n"
        f"Observations:\n{format_observations_for_prompt(inp.observations)}\n"
    )
    return await generate_structured_response(
        system_prompt=POLICY_PROMPT,
        user_content=content,
        response_model=InterpreterOutput,
        temperature=0.2,
    )
