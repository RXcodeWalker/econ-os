from typing import List
from app.orchestrator.state import ResearchPlan, MarketPoint
from app.tools.market_news import fetch_market_data

async def run_market_agent(plan: ResearchPlan) -> List[MarketPoint]:
    """
    Market Research Agent fetches qualitative and quantitative market data.
    """
    if not plan.news_queries:
        return []
        
    return await fetch_market_data(plan.news_queries)
