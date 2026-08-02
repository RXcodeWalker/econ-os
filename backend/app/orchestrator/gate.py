"""Rules-only sufficiency gate — no LLM cognition."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from app.orchestrator.state import (
    ExecutionPolicy,
    Finding,
    GapReport,
    Lane,
    RawObservation,
    ResearchPlan,
    SemanticEvidenceRequest,
)


@dataclass
class GateResult:
    passed: bool
    gap: GapReport = field(default_factory=GapReport)


def evaluate_sufficiency(
    plan: ResearchPlan,
    observations: List[RawObservation],
    findings: List[Finding],
    policy: ExecutionPolicy,
    pending_gap_hints: List[SemanticEvidenceRequest] | None = None,
) -> GateResult:
    required_lanes: List[Lane] = list(plan.sufficiency.required_lanes or plan.lanes)
    required_lanes = [l for l in required_lanes if l in policy.allowed_lanes]
    min_findings = max(plan.sufficiency.min_findings_per_lane, policy.min_findings_per_lane)

    live_obs = [o for o in observations if not o.failed]
    missing_lanes: List[Lane] = []
    for lane in required_lanes:
        lane_findings = [f for f in findings if f.lane == lane and not f.unsupported]
        lane_obs = [o for o in live_obs if o.lane == lane]
        if plan.sufficiency.require_nonempty_observations and not lane_obs:
            missing_lanes.append(lane)
            continue
        if len(lane_findings) < min_findings:
            missing_lanes.append(lane)

    missing_families: List[str] = []
    for fam in plan.sufficiency.required_families:
        if not any((o.family or "").lower() == fam.lower() for o in live_obs):
            missing_families.append(fam)

    hints = list(pending_gap_hints or [])
    if missing_lanes or missing_families or hints:
        # synthesize gap requests for missing lanes if no hints
        gap_reqs = list(hints)
        for lane in missing_lanes:
            if not any(r.lane == lane for r in gap_reqs):
                gap_reqs.append(
                    SemanticEvidenceRequest(
                        lane=lane,
                        need=f"Additional evidence for lane {lane} regarding: {plan.sub_questions[:1] or plan.thought_process[:120]}",
                        families=["cpi", "fed_funds", "gdp"] if lane == "MACRO" else [],
                        topics=plan.sub_questions[:2],
                    )
                )
        gap = GapReport(
            missing_lanes=missing_lanes,
            missing_families=missing_families,
            gap_hints=gap_reqs,
            reason="Insufficient coverage for required lanes/families",
        )
        return GateResult(passed=False, gap=gap)

    return GateResult(passed=True)
