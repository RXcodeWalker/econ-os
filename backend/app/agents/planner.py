import json
from openai import AsyncOpenAI
from app.config import settings
from app.orchestrator.state import ResearchPlan

client = AsyncOpenAI(
    api_key=settings.NVIDIA_API_KEY,
    base_url="https://integrate.api.nvidia.com/v1"
)

PLANNER_PROMPT = """You are the Planner Agent for EconOS.
Given a user's economic or financial query, decompose it into a Research Plan.
You need to identify:
- focus_areas: e.g. macroeconomics, semiconductors, monetary policy
- target_countries: e.g. US, India, Eurozone
- target_tickers: e.g. NVDA, AAPL, None if not applicable
- fred_series_to_check: e.g. ["CPIAUCSL", "FEDFUNDS", "GDP"] (Guess the FRED series IDs)
- news_queries: e.g. ["NVIDIA earnings impact", "US inflation trends"]
"""

async def run_planner(query: str) -> ResearchPlan:
    response = await client.beta.chat.completions.parse(
        model="meta/llama3-8b-instruct",
        messages=[
            {"role": "system", "content": PLANNER_PROMPT},
            {"role": "user", "content": query}
        ],
        response_format=ResearchPlan,
        temperature=0.1
    )
    return response.choices[0].message.parsed
