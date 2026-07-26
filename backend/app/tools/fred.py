import os
import httpx
import asyncio
import logging
from typing import List
from app.config import settings
from app.orchestrator.state import Evidence
from app.tracing import trace_tool_call

logger = logging.getLogger(__name__)

async def fetch_fred_data(series_ids: List[str]) -> List[Evidence]:
    results = []

    # If no real API key, return MOCK data that conforms to Evidence
    if not settings.FRED_API_KEY or settings.FRED_API_KEY == "mock":
        for sid in series_ids:
            val = "5.25" if "RATE" in sid.upper() or "FUNDS" in sid.upper() else "3.1"
            results.append(Evidence(
                source="FRED (Mock)",
                title=f"Mocked Indicator for {sid}",
                url=f"https://fred.stlouisfed.org/series/{sid}",
                extracted_text=f"The latest mock value for {sid} is {val} as of 2026-07-01.",
                confidence_score=0.5,
                relevance_explanation="Mock data used as API key was not provided.",
                raw_data={"type": "chart", "series_id": sid, "data": [{"date": "2026-07-01", "value": float(val)}]}
            ))
        await trace_tool_call(
            "fetch_fred_data",
            input={"series_ids": series_ids},
            output={"evidence_count": len(results)},
        )
        return results

    # Real implementation with timeouts and retries
    timeout = httpx.Timeout(10.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        for sid in series_ids:
            success = False
            for attempt in range(3):
                try:
                    url = f"https://api.stlouisfed.org/fred/series/observations?series_id={sid}&api_key={settings.FRED_API_KEY}&file_type=json&sort_order=desc"
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        data = resp.json()
                        observations = data.get('observations', [])[:12] # Get last 12 observations for chart
                        
                        if observations:
                            latest_obs = observations[0]
                            # Prepare chart data, removing missing values "."
                            chart_data = [{"date": o["date"], "value": float(o["value"])} for o in observations if o["value"] != "."]
                            chart_data.reverse() # chronological for charts
                            
                            results.append(Evidence(
                                source="Federal Reserve Economic Data (FRED)",
                                title=f"FRED Series: {sid}",
                                url=f"https://fred.stlouisfed.org/series/{sid}",
                                extracted_text=f"The latest value for {sid} is {latest_obs['value']} as of {latest_obs['date']}.",
                                confidence_score=1.0,
                                relevance_explanation="Official macroeconomic indicator.",
                                raw_data={"type": "chart", "series_id": sid, "data": chart_data}
                            ))
                        success = True
                        break
                except Exception as e:
                    logger.warning(f"FRED fetch attempt {attempt+1} failed for {sid}: {str(e)}")
                    await asyncio.sleep(1)
            
            if not success:
                # Fallback to error evidence
                results.append(Evidence(
                    source="FRED", 
                    title=f"Error {sid}",
                    url=None,
                    extracted_text="N/A",
                    confidence_score=0.0,
                    relevance_explanation="Failed to fetch data."
                ))

    await trace_tool_call(
        "fetch_fred_data",
        input={"series_ids": series_ids},
        output={"evidence_count": len(results), "sources": [e.source for e in results]},
    )
    return results
