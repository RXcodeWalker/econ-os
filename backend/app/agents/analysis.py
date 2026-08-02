"""Backward-compatible export — prefer app.agents.analyst.run_analyst."""

from app.agents.analyst import run_analyst

async def run_analysis_agent(query, evidence):
    raise RuntimeError(
        "run_analysis_agent removed; use app.agents.analyst.run_analyst with AnalystInput"
    )

__all__ = ["run_analyst", "run_analysis_agent"]
