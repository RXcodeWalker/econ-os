"""Acquisition runtime — adapters + parallel tool execution. Not an agent."""

from __future__ import annotations

import asyncio
import logging
from typing import List

from app.acquisition.adapters import adapt_request
from app.orchestrator.state import ExecutionPolicy, RawObservation, SemanticEvidenceRequest
from app.tools.fred import fred_observations
from app.tools.market_data import ticker_fundamentals, ticker_news, web_search
from app.tools.calc_transform import calc_transform

logger = logging.getLogger(__name__)

TOOL_REGISTRY = {
    "fred_observations": fred_observations,
    "ticker_fundamentals": ticker_fundamentals,
    "ticker_news": ticker_news,
    "web_search": web_search,
    "calc_transform": calc_transform,
}


async def run_acquisition(
    requests: List[SemanticEvidenceRequest],
    policy: ExecutionPolicy,
    *,
    apply_yoy_transform: bool = False,
) -> List[RawObservation]:
    """Translate semantic requests → tools → immutable RawObservations."""
    call_specs: list[dict] = []
    for req in requests:
        if req.lane not in policy.allowed_lanes and req.lane != "MACRO":
            # allow MACRO backdrop from POLICY adapter even if MACRO not selected? 
            # Prefer strict: only allowed lanes + incidental MACRO from policy adapter labeled MACRO
            if req.lane not in policy.allowed_lanes:
                continue
        call_specs.extend(adapt_request(req))

    # de-dupe identical tool calls
    seen = set()
    unique_specs = []
    for spec in call_specs:
        key = (spec["tool"], tuple(sorted((spec.get("kwargs") or {}).items(), key=lambda x: str(x))))
        # kwargs may contain unhashable lists — stringify
        key = (spec["tool"], repr(sorted((k, repr(v)) for k, v in (spec.get("kwargs") or {}).items())))
        if key in seen:
            continue
        seen.add(key)
        unique_specs.append(spec)

    async def _invoke(spec: dict) -> List[RawObservation]:
        fn = TOOL_REGISTRY.get(spec["tool"])
        if not fn:
            return []
        kwargs = dict(spec.get("kwargs") or {})
        if spec["tool"] == "fred_observations":
            kwargs.setdefault("retries", policy.tool_retries)
        try:
            return await fn(**kwargs)
        except Exception as e:
            logger.warning("Tool %s failed: %s", spec["tool"], e)
            return []

    batches = await asyncio.gather(*[_invoke(s) for s in unique_specs]) if unique_specs else []
    observations: List[RawObservation] = []
    for batch in batches:
        observations.extend(batch)

    if apply_yoy_transform and observations:
        ts = [o for o in observations if o.modality == "timeseries" and not o.failed]
        if ts:
            observations.extend(await calc_transform(ts, op="yoy", lane="MACRO"))

    return observations
