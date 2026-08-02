"""Project immutable observations (+ findings) into legacy Evidence for API/UI."""

from __future__ import annotations

from typing import List
from app.orchestrator.state import Evidence, Finding, RawObservation


def project_observations_to_evidence(
    observations: List[RawObservation],
    findings: List[Finding] | None = None,
) -> List[Evidence]:
    findings = findings or []
    finding_by_obs: dict[str, list[str]] = {}
    for f in findings:
        for oid in f.observation_ids:
            finding_by_obs.setdefault(oid, []).append(f.id)

    out: List[Evidence] = []
    for obs in observations:
        if isinstance(obs.content, dict):
            text = str(obs.content.get("text") or obs.content)
            raw = None
            if obs.content.get("type") == "chart":
                raw = {
                    "type": "chart",
                    "series_id": obs.content.get("series_id"),
                    "data": obs.content.get("data") or [],
                }
            elif obs.content.get("type") == "transform":
                raw = obs.content
        else:
            text = str(obs.content)
            raw = None
        prior = obs.source_reliability_prior

        out.append(
            Evidence(
                source=obs.provenance.source_org or obs.provenance.tool_name,
                title=obs.title,
                url=obs.provenance.url,
                extracted_text=text,
                confidence_score=0.0 if obs.failed else prior,
                relevance_explanation="",  # tools never invent relevance narratives
                raw_data=raw,
                observation_id=obs.id,
                finding_ids=finding_by_obs.get(obs.id, []),
            )
        )
    return out


def split_macro_market_evidence(evidence: List[Evidence], observations: List[RawObservation]) -> tuple[list, list]:
    by_id = {o.id: o for o in observations}
    macro, market = [], []
    for e in evidence:
        obs = by_id.get(e.observation_id or "")
        lane = obs.lane if obs else "MARKETS"
        if lane == "MACRO":
            macro.append(e.model_dump())
        else:
            market.append(e.model_dump())
    return macro, market
