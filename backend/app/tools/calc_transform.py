"""Deterministic calc transforms over timeseries observations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from app.orchestrator.state import Lane, Provenance, RawObservation, new_id
from app.tools.reliability import prior_for_source
from app.tracing import trace_tool_call


def _extract_series(obs: RawObservation) -> list[dict]:
    if isinstance(obs.content, dict) and isinstance(obs.content.get("data"), list):
        return obs.content["data"]
    return []


def yoy_change(series: list[dict]) -> Dict[str, Any] | None:
    if len(series) < 2:
        return None
    latest = series[-1]
    # approximate YoY: compare to point ~12 observations earlier if monthly-ish
    prior = series[0] if len(series) < 12 else series[-12]
    try:
        lv, pv = float(latest["value"]), float(prior["value"])
        if pv == 0:
            return None
        return {
            "latest_date": latest.get("date"),
            "prior_date": prior.get("date"),
            "latest": lv,
            "prior": pv,
            "yoy_pct": round(100.0 * (lv - pv) / abs(pv), 2),
        }
    except (TypeError, ValueError, KeyError):
        return None


async def calc_transform(
    observations: List[RawObservation],
    *,
    op: str = "yoy",
    lane: Lane = "MACRO",
) -> List[RawObservation]:
    results: List[RawObservation] = []
    now = datetime.now(timezone.utc).isoformat()

    for obs in observations:
        if obs.failed or obs.modality not in ("timeseries", "fundamentals"):
            continue
        series = _extract_series(obs)
        payload = None
        if op == "yoy":
            payload = yoy_change(series)
        if not payload:
            continue
        sid = series[-1].get("date") if series else obs.id
        text = (
            f"Transform {op} on {obs.title}: "
            f"YoY change {payload.get('yoy_pct')}% "
            f"({payload.get('prior')} → {payload.get('latest')})."
        )
        results.append(
            RawObservation(
                id=new_id("obs"),
                modality="transform",
                lane=lane,
                title=f"{op.upper()} transform: {obs.title}",
                content={"type": "transform", "op": op, "source_observation_id": obs.id, "result": payload, "text": text},
                provenance=Provenance(
                    tool_name="calc_transform",
                    request={"op": op, "source_observation_id": obs.id},
                    retrieved_at=now,
                    source_org="calc_transform",
                ),
                source_reliability_prior=prior_for_source("calc_transform"),
                family=obs.family,
            )
        )

    await trace_tool_call(
        "calc_transform",
        input={"op": op, "input_count": len(observations)},
        output={"observation_count": len(results)},
    )
    return results
