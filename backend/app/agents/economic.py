from typing import List
from app.orchestrator.state import ResearchPlan, Evidence
from app.tools.fred import fetch_fred_data

async def run_economic_agent(plan: ResearchPlan) -> List[Evidence]:
    """
    Economic Research Agent fetches macro indicators from FRED.
    """
    if not plan.macro_indicators:
        return []
    
    return await fetch_fred_data(plan.macro_indicators)
