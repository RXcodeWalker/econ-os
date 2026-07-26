import json
from openai import AsyncOpenAI
from app.config import settings
from app.orchestrator.state import IntegratedAnalysis, MacroPoint, MarketPoint
from typing import List, Dict, Tuple
from pydantic import BaseModel

client = AsyncOpenAI(
    api_key=settings.NVIDIA_API_KEY,
    base_url="https://integrate.api.nvidia.com/v1"
)

REPORT_PROMPT = """You are the Report & Verification Agent for EconOS.
Your job is to generate a final markdown report that is professional, 
well-structured, and cites evidence using numerical footnotes (e.g. [1]).
You must strictly base your numbers on the provided evidence. 
Also, return a list of citations used.
"""

class FinalReportOutput(BaseModel):
    markdown_report: str
    citations: List[str]

async def run_report_agent(
    query: str, 
    analysis: IntegratedAnalysis, 
    macro_data: List[MacroPoint], 
    market_data: List[MarketPoint]
) -> Tuple[str, List[Dict[str, str]]]:
    
    evidence_text = f"Macro:\n" + "\n".join([f"- {m.title}: {m.value}" for m in macro_data])
    evidence_text += f"\nMarket:\n" + "\n".join([f"- {m.title}: {m.snippet}" for m in market_data])
    
    content = f"Query: {query}\n\nSynthesis:\n{analysis.synthesis}\n\nRisks:\n{analysis.downside_risks}\n\nEvidence:\n{evidence_text}"
    
    response = await client.beta.chat.completions.parse(
        model="meta/llama3-8b-instruct",
        messages=[
            {"role": "system", "content": REPORT_PROMPT},
            {"role": "user", "content": content}
        ],
        response_format=FinalReportOutput,
        temperature=0.2
    )
    
    parsed = response.choices[0].message.parsed
    formatted_citations = [{"id": str(i+1), "text": cit} for i, cit in enumerate(parsed.citations)]
    return parsed.markdown_report, formatted_citations
