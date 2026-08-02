"""Deprecated — report is deterministic template (orchestrator.report_template)."""

async def run_report_agent(query, analysis, evidence):
    raise RuntimeError(
        "run_report_agent removed; use app.orchestrator.report_template.render_report"
    )
