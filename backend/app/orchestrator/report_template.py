"""Deterministic report template — no LLM; no new claims."""

from __future__ import annotations

from typing import List

from app.orchestrator.state import (
    AnalysisBundle,
    CritiqueReport,
    FinalReport,
    Finding,
    RawObservation,
    ReportCitation,
    ReportInput,
)
from app.agents.prompt_utils import observation_text


def _claim_lineage(
    analysis: AnalysisBundle,
    findings: List[Finding],
    observations: List[RawObservation],
) -> List[ReportCitation]:
    finding_map = {f.id: f for f in findings}
    obs_map = {o.id: o for o in observations}
    citations: List[ReportCitation] = []
    for i, claim in enumerate(analysis.claims, start=1):
        fids = claim.support_finding_ids
        oids: list[str] = []
        for fid in fids:
            f = finding_map.get(fid)
            if f:
                oids.extend(f.observation_ids)
        oids = list(dict.fromkeys(oids))
        label_parts = []
        url = None
        for oid in oids[:2]:
            obs = obs_map.get(oid)
            if obs:
                label_parts.append(obs.title)
                url = url or obs.provenance.url
        citations.append(
            ReportCitation(
                index=i,
                claim_id=claim.id,
                finding_ids=fids,
                observation_ids=oids,
                label="; ".join(label_parts) or claim.statement[:80],
                url=url,
            )
        )
    return citations


def render_report(inp: ReportInput) -> FinalReport:
    analysis = inp.analysis
    critique = inp.critique
    citations = _claim_lineage(analysis, inp.findings, inp.observations)

    claim_lines = []
    for i, claim in enumerate(analysis.claims, start=1):
        conf = critique.claim_confidence.get(claim.id)
        conf_txt = f" (confidence {conf:.2f})" if conf is not None else ""
        claim_lines.append(f"- [{i}] {claim.statement}{conf_txt}")

    hedges = critique.required_hedges or []
    hedge_block = "\n".join(f"- {h}" for h in hedges) if hedges else "- None required."

    challenges = critique.challenges or []
    challenge_block = (
        "\n".join(f"- ({c.severity}) {c.argument} [claim {c.claim_id}]" for c in challenges)
        if challenges
        else "- No material challenges recorded."
    )

    mechanisms = "\n".join(f"- {m}" for m in analysis.mechanisms) or "- None stated."
    scenarios = "\n".join(
        f"- {s.get('name', 'scenario')}: {s.get('description', s)}" for s in analysis.scenarios
    ) or "- None stated."
    assumptions = "\n".join(f"- {a}" for a in analysis.assumptions) or "- None stated."
    missing = "\n".join(f"- {m}" for m in analysis.missing_information) or "- None stated."
    contradictions = (
        "\n".join(f"- {c}" for c in analysis.contradictions_surfaced) or "- None surfaced."
    )

    sources = []
    legacy_citations = []
    for c in citations:
        line = f"[{c.index}] claim:{c.claim_id} — {c.label}"
        if c.url:
            line += f" ({c.url})"
        sources.append(line)
        legacy_citations.append(
            {
                "id": str(c.index),
                "claim_id": c.claim_id,
                "title": c.label,
                "url": c.url or "",
            }
        )

    confidence_summary = (
        f"Overall confidence: {critique.overall_confidence:.2f}. "
        f"Hedges applied: {len(hedges)}. Challenges: {len(challenges)}."
    )

    macro_findings = [f for f in inp.findings if f.lane == "MACRO"]
    market_findings = [f for f in inp.findings if f.lane in ("MARKETS", "COMPANY")]
    policy_findings = [f for f in inp.findings if f.lane == "POLICY"]

    def _findings_para(items: List[Finding]) -> str:
        if not items:
            return "No findings in this lane."
        return " ".join(f"{f.statement} [{f.id}]" for f in items[:6])

    md = f"""## Executive Summary

{analysis.thesis}

**Confidence:** {confidence_summary}

## Macroeconomic Context

{_findings_para(macro_findings)}

## Market Evidence

{_findings_para(market_findings)}

## Policy Context

{_findings_para(policy_findings)}

## Analysis

{analysis.bull_case}

**Bear case:** {analysis.bear_case}

### Claims
{chr(10).join(claim_lines) or "- No claims."}

## Causal Relationships

{mechanisms}

## Scenarios

{scenarios}

## Risks & Assumptions

### Required hedges
{hedge_block}

### Critic challenges
{challenge_block}

### Assumptions
{assumptions}

### Missing information
{missing}

### Contradictions surfaced
{contradictions}

## Key Takeaways

{chr(10).join(claim_lines) or "- See analysis."}

## Sources

{chr(10).join(sources) or "- No citations."}
"""

    return FinalReport(
        markdown_content=md.strip() + "\n",
        citations=legacy_citations,
        confidence_summary=confidence_summary,
        report_citations=citations,
    )


def lineage_is_complete(report: FinalReport, analysis: AnalysisBundle, findings: List[Finding]) -> bool:
    """Every claim referenced in report citations has finding→observation chain (or unsupported)."""
    finding_map = {f.id: f for f in findings}
    claim_ids = {c.id for c in analysis.claims}
    for rc in report.report_citations:
        if rc.claim_id not in claim_ids:
            return False
        if not rc.finding_ids:
            return False
        for fid in rc.finding_ids:
            f = finding_map.get(fid)
            if not f:
                return False
            if not f.unsupported and not f.observation_ids:
                return False
    # every claim must appear
    cited = {rc.claim_id for rc in report.report_citations}
    return claim_ids <= cited
