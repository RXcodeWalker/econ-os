from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class MacroPoint(BaseModel):
    series_id: str
    title: str
    value: str
    date: str

class MarketPoint(BaseModel):
    source: str
    title: str
    snippet: str
    url: Optional[str] = None

class ResearchPlan(BaseModel):
    thought_process: str = Field(description="Step-by-step reasoning for the plan")
    focus_areas: List[str]
    target_countries: List[str]
    target_tickers: List[str]
    fred_series_to_check: List[str] = []
    news_queries: List[str] = []

class IntegratedAnalysis(BaseModel):
    thought_process: str = Field(description="Step-by-step reasoning integrating the data")
    macro_summary: str
    market_summary: str
    downside_risks: List[str]
    bull_case: str
    bear_case: str
    synthesis: str

class EconOSState(BaseModel):
    session_id: str
    query: str
    status: str = "INITIATED"
    
    # Agent Outputs
    plan: Optional[ResearchPlan] = None
    macro_data: List[MacroPoint] = []
    market_data: List[MarketPoint] = []
    analysis: Optional[IntegratedAnalysis] = None
    final_report: Optional[str] = None
    citations: List[Dict[str, str]] = []
    
    # Audit & Error Logs
    logs: List[str] = []
    verification_passed: bool = True
