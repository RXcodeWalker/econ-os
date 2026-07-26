from typing import List
from app.orchestrator.state import ResearchPlan, Evidence
from app.tools.market_data import fetch_market_data

async def run_market_agent(plan: ResearchPlan) -> List[Evidence]:
    """
    Market Research Agent fetches qualitative and quantitative market data.
    """
    if not plan.market_queries and not plan.target_tickers:
        return []
        
    return await fetch_market_data(plan.market_queries, plan.target_tickers)
