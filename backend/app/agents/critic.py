"""Contrarian Critic — quality, hedges, confidence calibration."""

from __future__ import annotations

from app.llm import generate_structured_response
from app.orchestrator.state import CritiqueReport, CriticInput


CRITIC_PROMPT = """You are the Contrarian Critic for EconOS.
Adversarially review the AnalysisBundle against Findings.

Rules:
- Challenge weakest claims, causal overreach, and selection bias.
- Emit claim_confidence keyed by claim_id (0-1) and overall_confidence.
- required_hedges must be concrete phrases the report must include.
- Set must_reopen_research=true only for critical evidence gaps; include gap_requests as SEMANTIC needs (no FRED IDs).
- Do NOT invent counter-observations. Do NOT rewrite the full thesis. Do NOT fetch data.
- Prefer lowering confidence when contradictions were ignored.
"""


async def run_critic(inp: CriticInput) -> CritiqueReport:
    claims = "\n".join(
        f"- {c.id}: {c.statement} (findings={c.support_finding_ids})" for c in inp.analysis.claims
    )
    findings = "\n".join(
        f"- {f.id} [{f.lane}] strength={f.support_strength}: {f.statement}" for f in inp.findings
    )
    content = (
        f"Query: {inp.query}\n"
        f"Thesis: {inp.analysis.thesis}\n"
        f"Contradictions surfaced: {inp.analysis.contradictions_surfaced}\n"
        f"Missing: {inp.analysis.missing_information}\n\n"
        f"Claims:\n{claims}\n\nFindings:\n{findings}\n"
    )
    try:
        report = await generate_structured_response(
            system_prompt=CRITIC_PROMPT,
            user_content=content,
            response_model=CritiqueReport,
            temperature=0.3,
        )
    except Exception:
        # Fail closed: low confidence, force hedges
        claim_conf = {c.id: 0.35 for c in inp.analysis.claims}
        return CritiqueReport(
            challenges=[],
            required_hedges=["Evidence quality is limited; treat conclusions as provisional."],
            claim_confidence=claim_conf,
            overall_confidence=0.35,
            must_reopen_research=False,
            thought_process="Critic schema failure — fail-closed low confidence.",
        )

    # Ensure every claim has a confidence entry
    for c in inp.analysis.claims:
        report.claim_confidence.setdefault(c.id, max(0.2, report.overall_confidence))
    return report
