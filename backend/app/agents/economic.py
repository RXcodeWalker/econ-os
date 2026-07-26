from typing import List
from app.orchestrator.state import ResearchPlan, MacroPoint
from app.tools.fred import fetch_fred_data

async def run_economic_agent(plan: ResearchPlan) -> List[MacroPoint]:
    """
    Economic Research Agent fetches macro indicators from FRED.
    """
    if not plan.fred_series_to_check:
        return []
    
    return await fetch_fred_data(plan.fred_series_to_check)
