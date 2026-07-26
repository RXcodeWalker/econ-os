import json
from app.config import settings
from app.orchestrator.state import ResearchPlan
from app.llm import generate_structured_response

PLANNER_PROMPT = """You are the Planner Agent for EconOS.
Given a user's economic or financial query, decompose it into a Research Plan.
First, explain your thought process in the 'thought_process' field.
Then identify:
- intent_category: "MACRO_ONLY", "MARKET_ONLY", or "INTEGRATED"
- required_agents: List which agents to run based on intent. "ECONOMIC" for macro, "MARKET" for market, or both.
- macro_indicators: e.g. ["CPIAUCSL", "FEDFUNDS", "GDP"] (Guess the FRED series IDs, if ECONOMIC agent is needed)
- market_queries: e.g. ["NVIDIA earnings impact", "US inflation trends"] (if MARKET agent is needed)
- target_tickers: e.g. ["NVDA", "AAPL"] (if specific companies are mentioned and MARKET agent is needed)
- timeframe: e.g. "Last 5 years", "Current quarter"
"""

async def run_planner(query: str) -> ResearchPlan:
    return await generate_structured_response(
        system_prompt=PLANNER_PROMPT,
        user_content=query,
        response_model=ResearchPlan,
        temperature=0.1
    )
