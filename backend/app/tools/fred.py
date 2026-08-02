"""FRED tool — returns RawObservation only (no analytical confidence)."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import List

import httpx

from app.config import settings
from app.orchestrator.state import Lane, Provenance, RawObservation, new_id
from app.tools.reliability import prior_for_source
from app.tracing import trace_tool_call

logger = logging.getLogger(__name__)


async def fred_observations(
    series_ids: List[str],
    *,
    lane: Lane = "MACRO",
    family: str | None = None,
    retries: int = 3,
) -> List[RawObservation]:
    results: List[RawObservation] = []
    now = datetime.now(timezone.utc).isoformat()

    if not settings.FRED_API_KEY or settings.FRED_API_KEY == "mock":
        for sid in series_ids:
            val = "5.25" if "RATE" in sid.upper() or "FUNDS" in sid.upper() else "3.1"
            source = "FRED (Mock)"
            results.append(
                RawObservation(
                    id=new_id("obs"),
                    modality="timeseries",
                    lane=lane,
                    title=f"Mocked Indicator for {sid}",
                    content={
                        "type": "chart",
                        "series_id": sid,
                        "data": [{"date": "2026-07-01", "value": float(val)}],
                        "text": f"The latest mock value for {sid} is {val} as of 2026-07-01.",
                    },
                    provenance=Provenance(
                        tool_name="fred_observations",
                        request={"series_id": sid},
                        retrieved_at=now,
                        source_org=source,
                        url=f"https://fred.stlouisfed.org/series/{sid}",
                    ),
                    source_reliability_prior=prior_for_source(source),
                    family=family,
                )
            )
        await trace_tool_call(
            "fred_observations",
            input={"series_ids": series_ids},
            output={"observation_count": len(results), "mock": True},
        )
        return results

    timeout = httpx.Timeout(10.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        for sid in series_ids:
            success = False
            for attempt in range(retries):
                try:
                    url = (
                        "https://api.stlouisfed.org/fred/series/observations"
                        f"?series_id={sid}&api_key={settings.FRED_API_KEY}"
                        "&file_type=json&sort_order=desc"
                    )
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        data = resp.json()
                        observations = data.get("observations", [])[:12]
                        if observations:
                            latest = observations[0]
                            chart_data = [
                                {"date": o["date"], "value": float(o["value"])}
                                for o in observations
                                if o["value"] != "."
                            ]
                            chart_data.reverse()
                            source = "FRED"
                            results.append(
                                RawObservation(
                                    id=new_id("obs"),
                                    modality="timeseries",
                                    lane=lane,
                                    title=f"FRED Series: {sid}",
                                    content={
                                        "type": "chart",
                                        "series_id": sid,
                                        "data": chart_data,
                                        "text": (
                                            f"The latest value for {sid} is "
                                            f"{latest['value']} as of {latest['date']}."
                                        ),
                                    },
                                    provenance=Provenance(
                                        tool_name="fred_observations",
                                        request={"series_id": sid},
                                        retrieved_at=now,
                                        source_org=source,
                                        url=f"https://fred.stlouisfed.org/series/{sid}",
                                    ),
                                    source_reliability_prior=prior_for_source(source),
                                    family=family,
                                )
                            )
                        success = True
                        break
                except Exception as e:
                    logger.warning("FRED fetch attempt %s failed for %s: %s", attempt + 1, sid, e)
                    await asyncio.sleep(1)

            if not success:
                results.append(
                    RawObservation(
                        id=new_id("obs"),
                        modality="failed",
                        lane=lane,
                        title=f"Failed FRED fetch: {sid}",
                        content={"error": "fetch_failed", "series_id": sid},
                        provenance=Provenance(
                            tool_name="fred_observations",
                            request={"series_id": sid},
                            retrieved_at=now,
                            source_org="FRED",
                            url=f"https://fred.stlouisfed.org/series/{sid}",
                        ),
                        source_reliability_prior=0.0,
                        failed=True,
                        family=family,
                    )
                )

    await trace_tool_call(
        "fred_observations",
        input={"series_ids": series_ids},
        output={"observation_count": len(results), "failed": sum(1 for r in results if r.failed)},
    )
    return results


# Backward-compatible name used by old imports during migration
async def fetch_fred_data(series_ids: List[str]):
    return await fred_observations(series_ids)
