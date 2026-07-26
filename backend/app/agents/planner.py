import json
from app.config import settings
from app.orchestrator.state import ResearchPlan
from app.llm import generate_structured_response

PLANNER_PROMPT = """You are the Planner Agent for EconOS.
Given a user's economic or financial query, decompose it into a Research Plan.
First, explain your thought process in the 'thought_process' field.
Then identify:
- focus_areas: e.g. macroeconomics, semiconductors, monetary policy
- target_countries: e.g. US, India, Eurozone
- target_tickers: e.g. NVDA, AAPL, None if not applicable
- fred_series_to_check: e.g. ["CPIAUCSL", "FEDFUNDS", "GDP"] (Guess the FRED series IDs)
- news_queries: e.g. ["NVIDIA earnings impact", "US inflation trends"]
"""

async def run_planner(query: str) -> ResearchPlan:
    return await generate_structured_response(
        system_prompt=PLANNER_PROMPT,
        user_content=query,
        response_model=ResearchPlan,
        temperature=0.1
    )
