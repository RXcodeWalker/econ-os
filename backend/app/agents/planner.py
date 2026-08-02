"""Research Planner — semantic evidence requests only (no FRED IDs)."""

from __future__ import annotations

from app.llm import generate_structured_response
from app.orchestrator.state import (
    GapReport,
    PlannerInput,
    ResearchPlan,
    SemanticEvidenceRequest,
    SufficiencyCriteria,
)


PLANNER_PROMPT = """You are the Research Planner for EconOS.
Decompose the user's economic/financial question into a ResearchPlan.

Rules:
- Output SEMANTIC evidence needs only. Use indicator FAMILIES such as:
  cpi, core_cpi, inflation, fed_funds, rates, gdp, unemployment, housing, oil, fx_usd.
- NEVER invent FRED series IDs (no CPIAUCSL, FEDFUNDS, etc.).
- NEVER invent numeric facts or conclusions.
- Choose lanes from: MACRO, MARKETS, POLICY, COMPANY.
- evidence_requests[].need should be a plain-language information need.
- evidence_requests[].entities should hold tickers or company names when relevant.
- Set complexity to SIMPLE, STANDARD, or DEEP based on question breadth.
- sufficiency.required_lanes should match chosen lanes.
- If prior_gap is provided, emit a NARROW gap plan that only fills missing evidence.

policy_tier hint is provided; prefer not exceeding that breadth.
"""


async def run_planner(inp: PlannerInput) -> ResearchPlan:
    gap_json = inp.prior_gap.model_dump_json() if inp.prior_gap else "null"
    user_content = (
        f"Query: {inp.query}\n"
        f"policy_tier: {inp.policy_tier}\n"
        f"prior_gap: {gap_json}\n"
    )
    plan = await generate_structured_response(
        system_prompt=PLANNER_PROMPT,
        user_content=user_content,
        response_model=ResearchPlan,
        temperature=0.1,
    )
    # Ensure request ids and basic sufficiency
    if not plan.sufficiency.required_lanes:
        plan.sufficiency.required_lanes = list(plan.lanes)
    for req in plan.evidence_requests:
        if not req.request_id:
            from app.orchestrator.state import new_id
            req.request_id = new_id("req")
    if not plan.evidence_requests and plan.lanes:
        # minimal fallback requests
        for lane in plan.lanes:
            plan.evidence_requests.append(
                SemanticEvidenceRequest(
                    lane=lane,
                    need=inp.query,
                    families=["cpi", "fed_funds", "gdp"] if lane == "MACRO" else [],
                    topics=[inp.query] if lane != "MACRO" else [],
                )
            )
    return plan
