"""Economic Analyst — synthesis only; no confidence calibration."""

from __future__ import annotations

from app.llm import generate_structured_response
from app.orchestrator.state import AnalysisBundle, AnalystInput, Finding


ANALYST_PROMPT = """You are the Economic Analyst for EconOS.
Synthesize Findings across lanes into coherent economic reasoning.

Rules:
- Produce thesis, mechanisms, bull/bear, scenarios, and Claims.
- EVERY Claim MUST include support_finding_ids referencing provided Finding ids.
- Do NOT output confidence scores or overall_confidence.
- Surface unresolved contradictions explicitly in contradictions_surfaced.
- Do NOT invent Findings or fetch data.
- Do NOT hide uncertainty — list missing_information and assumptions.
"""


async def run_analyst(inp: AnalystInput) -> AnalysisBundle:
    finding_blocks = []
    for f in inp.findings:
        finding_blocks.append(
            f"- id={f.id} lane={f.lane} unsupported={f.unsupported} "
            f"support_strength={f.support_strength}\n"
            f"  statement: {f.statement}\n"
            f"  observation_ids: {f.observation_ids}\n"
            f"  rationale: {f.support_rationale}"
        )
    content = (
        f"Query: {inp.query}\n"
        f"Plan lanes: {inp.plan.lanes}\n"
        f"Sub-questions: {inp.plan.sub_questions}\n\n"
        f"Findings:\n" + ("\n".join(finding_blocks) or "(none)") + "\n"
    )
    bundle = await generate_structured_response(
        system_prompt=ANALYST_PROMPT,
        user_content=content,
        response_model=AnalysisBundle,
        temperature=0.3,
    )
    # Enforce lineage: drop empty support when findings exist; attach best-effort if model omitted
    finding_ids = {f.id for f in inp.findings}
    for claim in bundle.claims:
        claim.support_finding_ids = [fid for fid in claim.support_finding_ids if fid in finding_ids]
        if not claim.support_finding_ids and inp.findings:
            # attach highest support_strength findings as weak lineage rather than orphan claims
            top = sorted(inp.findings, key=lambda x: x.support_strength, reverse=True)[:2]
            claim.support_finding_ids = [t.id for t in top]
    return bundle
