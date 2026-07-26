import os
import httpx
import asyncio
import logging
from typing import List
from app.config import settings
from app.orchestrator.state import MacroPoint

logger = logging.getLogger(__name__)

async def fetch_fred_data(series_ids: List[str]) -> List[MacroPoint]:
    results = []
    
    # If no real API key, return MOCK data so MVP works seamlessly
    if not settings.FRED_API_KEY or settings.FRED_API_KEY == "mock":
        for sid in series_ids:
            results.append(MacroPoint(
                series_id=sid,
                title=f"Mocked Indicator for {sid}",
                value="5.25" if "RATE" in sid.upper() or "FUNDS" in sid.upper() else "3.1",
                date="2026-07-01"
            ))
        return results

    # Real implementation with timeouts and retries
    timeout = httpx.Timeout(10.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        for sid in series_ids:
            success = False
            for attempt in range(3):
                try:
                    url = f"https://api.stlouisfed.org/fred/series/observations?series_id={sid}&api_key={settings.FRED_API_KEY}&file_type=json&limit=1&sort_order=desc"
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        data = resp.json()
                        obs = data['observations'][0]
                        results.append(MacroPoint(
                            series_id=sid,
                            title=f"FRED Series: {sid}",
                            value=obs['value'],
                            date=obs['date']
                        ))
                        success = True
                        break
                except Exception as e:
                    logger.warning(f"FRED fetch attempt {attempt+1} failed for {sid}: {str(e)}")
                    await asyncio.sleep(1)
            
            if not success:
                # Fallback to mock on persistent error
                results.append(MacroPoint(series_id=sid, title=f"Error {sid}", value="N/A", date="N/A"))
                
    return results
