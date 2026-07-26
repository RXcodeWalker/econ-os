import json
from openai import AsyncOpenAI
from typing import List
from app.config import settings
from app.orchestrator.state import IntegratedAnalysis, MacroPoint, MarketPoint

client = AsyncOpenAI(
    api_key=settings.NVIDIA_API_KEY,
    base_url="https://integrate.api.nvidia.com/v1"
)

ANALYSIS_PROMPT = """You are the Integrated Analysis & Risk Agent for EconOS.
Given a user query and the retrieved evidence (Macro + Market data), 
synthesize a comprehensive analysis. Identify bull/bear cases and downside risks.
"""

async def run_analysis_agent(query: str, macro_data: List[MacroPoint], market_data: List[MarketPoint]) -> IntegratedAnalysis:
    macro_context = "\n".join([f"{m.title}: {m.value} ({m.date})" for m in macro_data])
    market_context = "\n".join([f"[{m.source}] {m.title}: {m.snippet}" for m in market_data])
    
    content = f"Query: {query}\n\nMacro Evidence:\n{macro_context}\n\nMarket Evidence:\n{market_context}"
    
    response = await client.beta.chat.completions.parse(
        model="meta/llama3-8b-instruct",
        messages=[
            {"role": "system", "content": ANALYSIS_PROMPT},
            {"role": "user", "content": content}
        ],
        response_format=IntegratedAnalysis,
        temperature=0.3
    )
    
    return response.choices[0].message.parsed
