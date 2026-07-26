from typing import List
from app.config import settings
from app.orchestrator.state import AnalysisResult, Evidence
from app.llm import generate_structured_response

ANALYSIS_PROMPT = """You are the Integrated Analysis & Risk Agent for EconOS.
Given a user query and the retrieved evidence, synthesize a comprehensive analysis.
You MUST output a structured JSON object according to the schema.
Explain your thought process first.
Identify causal relationships, state assumptions clearly, and explicitly mention any missing information.
Prioritize evidence with higher confidence_score.
"""

async def run_analysis_agent(query: str, evidence: List[Evidence]) -> AnalysisResult:
    # Sort evidence to show high confidence first to the LLM context
    sorted_ev = sorted(evidence, key=lambda e: e.confidence_score, reverse=True)
    
    evidence_context = []
    for i, ev in enumerate(sorted_ev):
        evidence_context.append(
            f"[{i+1}] Source: {ev.source} (Confidence: {ev.confidence_score})\n"
            f"Title: {ev.title}\n"
            f"Content: {ev.extracted_text}\n"
            f"Relevance: {ev.relevance_explanation}"
        )
        
    content = f"Query: {query}\n\nRanked Evidence:\n" + "\n\n".join(evidence_context)
    
    return await generate_structured_response(
        system_prompt=ANALYSIS_PROMPT,
        user_content=content,
        response_model=AnalysisResult,
        temperature=0.3
    )
