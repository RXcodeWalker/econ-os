from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal

class ToolResult(BaseModel):
    tool_name: str
    query_params: Dict[str, Any]
    raw_data: Any
    timestamp: str

class Evidence(BaseModel):
    source: str
    title: str
    url: Optional[str] = None
    extracted_text: str
    confidence_score: float = Field(ge=0.0, le=1.0, description="0.0 to 1.0 ranking")
    relevance_explanation: str
    raw_data: Optional[Dict[str, Any]] = None

class ResearchPlan(BaseModel):
    thought_process: str = Field(description="Step-by-step reasoning for the plan")
    intent_category: Literal["MACRO_ONLY", "MARKET_ONLY", "INTEGRATED"]
    required_agents: List[Literal["ECONOMIC", "MARKET"]]
    macro_indicators: List[str] = []
    market_queries: List[str] = []
    target_tickers: List[str] = []
    timeframe: str

class AnalysisResult(BaseModel):
    thought_process: str = Field(description="Step-by-step reasoning integrating the data")
    macroeconomic_context: str
    market_evidence_synthesis: str
    causal_relationships: List[str]
    bull_case: str
    bear_case: str
    downside_risks: List[str]
    key_takeaways: List[str]
    assumptions_made: List[str]
    missing_information: List[str]

class FinalReport(BaseModel):
    markdown_content: str
    citations: List[Dict[str, str]]

class EconOSState(BaseModel):
    session_id: str
    query: str
    status: str = "INITIATED"
    
    # Agent Outputs
    plan: Optional[ResearchPlan] = None
    evidence: List[Evidence] = []
    analysis: Optional[AnalysisResult] = None
    final_report: Optional[str] = None
    citations: List[Dict[str, str]] = []
    
    # Audit & Error Logs
    logs: List[str] = []
    verification_passed: bool = True
