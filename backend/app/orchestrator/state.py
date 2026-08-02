"""Typed artifacts, contracts, ExecutionPolicy, and legacy Evidence projection types."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field
import uuid


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


Lane = Literal["MACRO", "MARKETS", "POLICY", "COMPANY"]
Complexity = Literal["SIMPLE", "STANDARD", "DEEP"]


# ---------------------------------------------------------------------------
# Legacy UI/API shape (projection target — not produced by tools)
# ---------------------------------------------------------------------------

class Evidence(BaseModel):
    source: str
    title: str
    url: Optional[str] = None
    extracted_text: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    relevance_explanation: str = ""
    raw_data: Optional[Dict[str, Any]] = None
    observation_id: Optional[str] = None
    finding_ids: List[str] = []


# ---------------------------------------------------------------------------
# Immutable evidence
# ---------------------------------------------------------------------------

class Provenance(BaseModel):
    tool_name: str
    request: Dict[str, Any]
    retrieved_at: str
    source_org: Optional[str] = None
    url: Optional[str] = None


class RawObservation(BaseModel):
    id: str
    modality: Literal["timeseries", "fundamentals", "news", "search_snippet", "document", "transform", "failed"]
    lane: Lane
    title: str
    content: str | Dict[str, Any]
    provenance: Provenance
    source_reliability_prior: float = Field(ge=0.0, le=1.0)
    failed: bool = False
    family: Optional[str] = None  # e.g. cpi, fed_funds


# ---------------------------------------------------------------------------
# Semantic requests (planner → acquisition)
# ---------------------------------------------------------------------------

class SemanticEvidenceRequest(BaseModel):
    request_id: str = Field(default_factory=lambda: new_id("req"))
    lane: Lane
    need: str
    families: List[str] = []
    entities: List[str] = []  # tickers / company names
    topics: List[str] = []
    geography: str = "US"
    timeframe: str = "5y"
    priority: int = 1


class SufficiencyCriteria(BaseModel):
    min_findings_per_lane: int = 1
    required_lanes: List[Lane] = []
    required_families: List[str] = []
    require_nonempty_observations: bool = True


class GapReport(BaseModel):
    missing_lanes: List[Lane] = []
    missing_families: List[str] = []
    gap_hints: List[SemanticEvidenceRequest] = []
    reason: str = ""


class ResearchPlan(BaseModel):
    thought_process: str = ""
    complexity: Complexity = "STANDARD"
    lanes: List[Lane]
    sub_questions: List[str] = []
    evidence_requests: List[SemanticEvidenceRequest] = []
    sufficiency: SufficiencyCriteria = Field(default_factory=SufficiencyCriteria)
    timeframe: str = "5y"
    geography: List[str] = ["US"]


class PlannerInput(BaseModel):
    query: str
    prior_gap: Optional[GapReport] = None
    policy_tier: Complexity = "STANDARD"


# ---------------------------------------------------------------------------
# Derived reasoning artifacts
# ---------------------------------------------------------------------------

class Finding(BaseModel):
    id: str = Field(default_factory=lambda: new_id("find"))
    lane: Lane
    statement: str
    observation_ids: List[str] = []
    unsupported: bool = False
    support_strength: float = Field(ge=0.0, le=1.0, default=0.5)
    support_rationale: str = ""
    contradictions: List[str] = []
    time_scope: Optional[str] = None


class InterpreterInput(BaseModel):
    query: str
    plan_slice: Dict[str, Any]
    observations: List[RawObservation]


class InterpreterOutput(BaseModel):
    findings: List[Finding]
    gap_hints: List[SemanticEvidenceRequest] = []


class Claim(BaseModel):
    id: str = Field(default_factory=lambda: new_id("claim"))
    statement: str
    support_finding_ids: List[str] = []


class AnalysisBundle(BaseModel):
    thesis: str
    mechanisms: List[str] = []
    bull_case: str = ""
    bear_case: str = ""
    scenarios: List[Dict[str, Any]] = []
    claims: List[Claim] = []
    assumptions: List[str] = []
    missing_information: List[str] = []
    contradictions_surfaced: List[str] = []
    thought_process: str = ""


class AnalystInput(BaseModel):
    query: str
    plan: ResearchPlan
    findings: List[Finding]


class Challenge(BaseModel):
    claim_id: str
    severity: Literal["low", "medium", "high"] = "medium"
    argument: str


class CritiqueReport(BaseModel):
    challenges: List[Challenge] = []
    required_hedges: List[str] = []
    claim_confidence: Dict[str, float] = {}
    overall_confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    must_reopen_research: bool = False
    gap_requests: List[SemanticEvidenceRequest] = []
    thought_process: str = ""


class CriticInput(BaseModel):
    query: str
    plan: ResearchPlan
    findings: List[Finding]
    analysis: AnalysisBundle


class ReportCitation(BaseModel):
    index: int
    claim_id: str
    finding_ids: List[str] = []
    observation_ids: List[str] = []
    label: str = ""
    url: Optional[str] = None


class FinalReport(BaseModel):
    markdown_content: str
    citations: List[Dict[str, str]] = []
    confidence_summary: str = ""
    report_citations: List[ReportCitation] = []


class ReportInput(BaseModel):
    query: str
    analysis: AnalysisBundle
    critique: CritiqueReport
    findings: List[Finding]
    observations: List[RawObservation]


# ---------------------------------------------------------------------------
# Execution policy
# ---------------------------------------------------------------------------

class ExecutionPolicy(BaseModel):
    complexity: Complexity = "STANDARD"
    max_acquisition_loops: int = 2
    max_critic_reopens: int = 0
    max_llm_calls: int = 6
    timeout_budget_s: float = 180.0
    cost_budget_tokens: Optional[int] = None
    tool_retries: int = 3
    allowed_lanes: List[Lane] = Field(default_factory=lambda: ["MACRO", "MARKETS"])
    run_critic: bool = True
    min_findings_per_lane: int = 1
    low_confidence_threshold: float = 0.45
    memory_enabled: bool = False


# ---------------------------------------------------------------------------
# Append-only notebook (orchestrator-private)
# ---------------------------------------------------------------------------

class ArtifactNotebook(BaseModel):
    session_id: str
    query: str
    status: str = "INITIATED"
    policy: Optional[ExecutionPolicy] = None
    plans: List[ResearchPlan] = []
    observations: List[RawObservation] = []
    findings: List[Finding] = []
    analyses: List[AnalysisBundle] = []
    critiques: List[CritiqueReport] = []
    reports: List[FinalReport] = []
    acquisition_loops: int = 0
    critic_reopens: int = 0
    llm_calls: int = 0
    logs: List[str] = []

    def append_observations(self, items: List[RawObservation]) -> None:
        self.observations.extend(items)

    def append_findings(self, items: List[Finding]) -> None:
        self.findings.extend(items)

    @property
    def plan(self) -> Optional[ResearchPlan]:
        return self.plans[-1] if self.plans else None

    @property
    def analysis(self) -> Optional[AnalysisBundle]:
        return self.analyses[-1] if self.analyses else None

    @property
    def critique(self) -> Optional[CritiqueReport]:
        return self.critiques[-1] if self.critiques else None

    @property
    def final_report(self) -> Optional[FinalReport]:
        return self.reports[-1] if self.reports else None


# Backward-compat alias used by older imports
class EconOSState(BaseModel):
    session_id: str
    query: str
    status: str = "INITIATED"
    plan: Optional[ResearchPlan] = None
    evidence: List[Evidence] = []
    analysis: Optional[AnalysisBundle] = None
    final_report: Optional[str] = None
    citations: List[Dict[str, str]] = []
    logs: List[str] = []


# Deprecated / unused by tools
class ToolResult(BaseModel):
    tool_name: str
    query_params: Dict[str, Any]
    raw_data: Any
    timestamp: str


# Old AnalysisResult kept for any lingering references during migration
class AnalysisResult(AnalysisBundle):
    macroeconomic_context: str = ""
    market_evidence_synthesis: str = ""
    causal_relationships: List[str] = []
    downside_risks: List[str] = []
    key_takeaways: List[str] = []
    assumptions_made: List[str] = []
