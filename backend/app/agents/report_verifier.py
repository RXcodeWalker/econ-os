from typing import List, Dict
from app.config import settings
from app.orchestrator.state import AnalysisResult, Evidence, FinalReport
from app.llm import generate_structured_response

REPORT_PROMPT = """You are the Report & Verification Agent for EconOS.
Your sole job is to format the structured AnalysisResult into a professional, well-structured Markdown report.
You DO NOT generate new analysis. You simply map the structured conclusions into a readable format.

The report MUST include these specific sections:
# Executive Summary
# Macroeconomic Context
# Market Evidence
# Analysis (including Causal Relationships)
# Risks & Assumptions
# Key Takeaways
# Sources

You MUST cite evidence using numerical footnotes (e.g. [1]).
Return the formatted markdown and the list of citations used.
"""

async def run_report_agent(query: str, analysis: AnalysisResult, evidence: List[Evidence]) -> FinalReport:
    evidence_context = []
    for i, ev in enumerate(evidence):
        evidence_context.append(f"[{i+1}] {ev.source} - {ev.title} (Confidence: {ev.confidence_score})")
        
    content = f"Query: {query}\n\nAnalysis Results (JSON):\n{analysis.model_dump_json(indent=2)}\n\nEvidence List:\n" + "\n".join(evidence_context)
    
    return await generate_structured_response(
        system_prompt=REPORT_PROMPT,
        user_content=content,
        response_model=FinalReport,
        temperature=0.1
    )
