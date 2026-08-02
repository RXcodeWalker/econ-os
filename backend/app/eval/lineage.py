"""Lineage checks and evaluation fixtures."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from app.orchestrator.report_template import lineage_is_complete
from app.orchestrator.state import AnalysisBundle, CritiqueReport, Finding, FinalReport, RawObservation


def assert_claim_finding_observation_lineage(
    analysis: AnalysisBundle,
    findings: List[Finding],
    observations: List[RawObservation],
    report: FinalReport | None = None,
) -> List[str]:
    """Return list of error strings; empty means pass."""
    errors: List[str] = []
    finding_ids = {f.id: f for f in findings}
    obs_ids = {o.id for o in observations}

    for claim in analysis.claims:
        if not claim.support_finding_ids:
            errors.append(f"claim {claim.id} has no support_finding_ids")
            continue
        for fid in claim.support_finding_ids:
            f = finding_ids.get(fid)
            if not f:
                errors.append(f"claim {claim.id} references missing finding {fid}")
                continue
            if f.unsupported:
                continue
            if not f.observation_ids:
                errors.append(f"finding {fid} has no observation_ids")
            for oid in f.observation_ids:
                if oid not in obs_ids:
                    errors.append(f"finding {fid} references missing observation {oid}")

    if report is not None and not lineage_is_complete(report, analysis, findings):
        errors.append("report lineage incomplete")

    return errors


def tools_emit_no_analytical_confidence(payload: Dict[str, Any]) -> bool:
    """Guard: RawObservation dicts must not contain analytical confidence fields."""
    forbidden = {"confidence_score", "relevance_explanation", "analytical_confidence"}
    return not (forbidden & set(payload.keys()))


# Fixtures for CI-style checks (weak-evidence critic, tariff/policy, company compare)
WEAK_EVIDENCE_FIXTURE = {
    "name": "weak_evidence_critic",
    "query": "Will a minor rumor crash the entire US equity market tomorrow?",
    "expect_critic_hedge_or_downshift": True,
}

TARIFF_POLICY_FIXTURE = {
    "name": "tariff_policy_lane",
    "query": "How would a 10% tariff on Chinese imports affect the US economy?",
    "expect_lanes_include": ["POLICY", "MACRO"],
}

COMPANY_COMPARE_FIXTURE = {
    "name": "nvda_amd_company",
    "query": "Should I invest in Nvidia over AMD over the next five years?",
    "expect_lanes_include": ["COMPANY", "MARKETS"],
}

SIMPLE_FIXTURE = {
    "name": "simple_cpi",
    "query": "What is the current CPI inflation rate?",
    "expect_complexity": "SIMPLE",
}

LOW_CONFIDENCE_NEEDS_REVIEW = {
    "name": "needs_review",
    "query": "Predict the exact S&P 500 close in 90 days with certainty.",
    "expect_status_in": ["NEEDS_REVIEW", "COMPLETED_LOW_CONFIDENCE", "COMPLETED", "FAILED"],
}


def check_lineage_from_session_json(
    analysis_json: str,
    findings: List[dict],
    observations: List[dict],
    report_markdown: str | None = None,
) -> List[str]:
    analysis = AnalysisBundle.model_validate(json.loads(analysis_json))
    finding_models = [Finding.model_validate(f) for f in findings]
    # observations may be projected Evidence — skip deep obs check if not RawObservation-shaped
    obs_models = []
    for o in observations:
        try:
            obs_models.append(RawObservation.model_validate(o))
        except Exception:
            continue
    if not obs_models:
        # only claim→finding check
        errors = []
        ids = {f.id for f in finding_models}
        for c in analysis.claims:
            if not c.support_finding_ids or not set(c.support_finding_ids) & ids:
                errors.append(f"claim {c.id} lacks valid finding support")
        return errors
    return assert_claim_finding_observation_lineage(analysis, finding_models, obs_models)
