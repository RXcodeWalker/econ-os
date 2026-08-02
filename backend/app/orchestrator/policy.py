"""Resolve ExecutionPolicy from query heuristics and planner complexity."""

from __future__ import annotations

import re
from app.config import settings
from app.orchestrator.state import Complexity, ExecutionPolicy, Lane


_DEEP_HINTS = re.compile(
    r"\b(tariff|tax policy|fiscal|regulation|legislation|recession scenarios|"
    r"compare .+ and .+ over|five[- ]year|multi[- ]year|geopolitic)\b",
    re.I,
)
_SIMPLE_HINTS = re.compile(
    r"\b(what is (the )?(current|latest)|define|definition of|current (cpi|gdp|fed funds|unemployment))\b",
    re.I,
)
_POLICY_HINTS = re.compile(r"\b(tariff|tax|policy|regulation|legislation|sanction|subsidy)\b", re.I)
_COMPANY_HINTS = re.compile(
    r"\b(NVDA|AMD|AAPL|MSFT|GOOG|TSLA|invest in|vs\.?|versus|ticker|earnings|company)\b",
    re.I,
)


def infer_complexity(query: str) -> Complexity:
    if _SIMPLE_HINTS.search(query) and not _DEEP_HINTS.search(query):
        return "SIMPLE"
    if _DEEP_HINTS.search(query) or (_POLICY_HINTS.search(query) and _COMPANY_HINTS.search(query)):
        return "DEEP"
    return "STANDARD"


def resolve_execution_policy(
    query: str,
    plan_complexity: Complexity | None = None,
) -> ExecutionPolicy:
    complexity: Complexity = plan_complexity or infer_complexity(query)
    memory_enabled = bool(getattr(settings, "MEMORY_ENABLED", False))

    if complexity == "SIMPLE":
        return ExecutionPolicy(
            complexity="SIMPLE",
            max_acquisition_loops=1,
            max_critic_reopens=0,
            max_llm_calls=4,
            timeout_budget_s=90.0,
            tool_retries=3,
            allowed_lanes=_lanes_for_query(query, ["MACRO", "MARKETS"], single=True),
            run_critic=False,
            min_findings_per_lane=1,
            memory_enabled=memory_enabled,
        )

    if complexity == "DEEP":
        return ExecutionPolicy(
            complexity="DEEP",
            max_acquisition_loops=3,
            max_critic_reopens=1,
            max_llm_calls=12,
            timeout_budget_s=300.0,
            tool_retries=3,
            allowed_lanes=["MACRO", "MARKETS", "POLICY", "COMPANY"],
            run_critic=True,
            min_findings_per_lane=1,
            memory_enabled=memory_enabled,
        )

    # STANDARD
    lanes: list[Lane] = ["MACRO", "MARKETS"]
    if _POLICY_HINTS.search(query):
        lanes.append("POLICY")
    if _COMPANY_HINTS.search(query):
        lanes.append("COMPANY")
    return ExecutionPolicy(
        complexity="STANDARD",
        max_acquisition_loops=2,
        max_critic_reopens=0,
        max_llm_calls=8,
        timeout_budget_s=180.0,
        tool_retries=3,
        allowed_lanes=lanes,
        run_critic=True,
        min_findings_per_lane=1,
        memory_enabled=memory_enabled,
    )


def _lanes_for_query(query: str, candidates: list[Lane], single: bool) -> list[Lane]:
    if _COMPANY_HINTS.search(query) and "COMPANY" in candidates:
        pick: Lane = "COMPANY" if "COMPANY" in candidates else "MARKETS"
    elif _POLICY_HINTS.search(query) and "POLICY" in candidates:
        pick = "POLICY"
    elif _COMPANY_HINTS.search(query):
        pick = "MARKETS"
    else:
        pick = "MACRO"
    return [pick] if single else candidates


def clamp_plan_lanes(lanes: list[Lane], policy: ExecutionPolicy) -> list[Lane]:
    allowed = set(policy.allowed_lanes)
    filtered = [l for l in lanes if l in allowed]
    if not filtered:
        filtered = list(policy.allowed_lanes[:1]) or ["MACRO"]
    if policy.complexity == "SIMPLE":
        return filtered[:1]
    return filtered
