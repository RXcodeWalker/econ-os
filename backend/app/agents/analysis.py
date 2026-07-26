import json
from typing import List
from app.config import settings
from app.orchestrator.state import IntegratedAnalysis, MacroPoint, MarketPoint
from app.llm import generate_structured_response

ANALYSIS_PROMPT = """You are the Integrated Analysis & Risk Agent for EconOS.
Given a user query and the retrieved evidence (Macro + Market data), 
synthesize a comprehensive analysis. First explain your thought process.
Then identify bull/bear cases, downside risks, and provide a final synthesis.
"""

async def run_analysis_agent(query: str, macro_data: List[MacroPoint], market_data: List[MarketPoint]) -> IntegratedAnalysis:
    macro_context = "\n".join([f"{m.title}: {m.value} ({m.date})" for m in macro_data])
    market_context = "\n".join([f"[{m.source}] {m.title}: {m.snippet}" for m in market_data])
    
    content = f"Query: {query}\n\nMacro Evidence:\n{macro_context}\n\nMarket Evidence:\n{market_context}"
    
    return await generate_structured_response(
        system_prompt=ANALYSIS_PROMPT,
        user_content=content,
        response_model=IntegratedAnalysis,
        temperature=0.3
    )
