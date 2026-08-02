"""Offline evaluation harness — lineage + fixture expectations.

Usage:
  python -m app.eval.harness
  python -m app.eval.harness --live
"""

from __future__ import annotations

import asyncio
import json
import sys
import uuid

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.models import Base, ResearchSession
from app.eval.lineage import (
    COMPANY_COMPARE_FIXTURE,
    SIMPLE_FIXTURE,
    TARIFF_POLICY_FIXTURE,
    WEAK_EVIDENCE_FIXTURE,
    assert_claim_finding_observation_lineage,
)
from app.orchestrator.policy import infer_complexity, resolve_execution_policy
from app.orchestrator.runner import run_research_pipeline
from app.orchestrator.state import AnalysisBundle, Claim, Finding, FinalReport, RawObservation, ReportCitation
from app.tracing import init_agenthog


async def _run_one(question: str) -> ResearchSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    session_id = f"eval_{uuid.uuid4().hex[:8]}"
    async with Session() as db:
        db.add(ResearchSession(id=session_id, query=question, status="PENDING"))
        await db.commit()
        await run_research_pipeline(session_id, question, db)
        return await db.get(ResearchSession, session_id)


def test_policy_tiers_unit():
    assert infer_complexity("What is the current CPI inflation rate?") == "SIMPLE"
    p = resolve_execution_policy("What is the current CPI inflation rate?")
    assert p.complexity == "SIMPLE"
    assert p.run_critic is False
    assert p.max_acquisition_loops == 1

    deep = resolve_execution_policy(
        "How would a 10% tariff on Chinese imports affect NVDA vs AMD over five years?"
    )
    assert deep.complexity == "DEEP"
    assert "POLICY" in deep.allowed_lanes
    assert deep.max_critic_reopens >= 1
    print("PASS test_policy_tiers_unit")


def test_lineage_unit():
    obs = [
        RawObservation.model_validate(
            {
                "id": "obs_1",
                "modality": "timeseries",
                "lane": "MACRO",
                "title": "CPI",
                "content": "3.1",
                "provenance": {
                    "tool_name": "fred_observations",
                    "request": {},
                    "retrieved_at": "t",
                    "source_org": "FRED",
                },
                "source_reliability_prior": 1.0,
            }
        )
    ]
    findings = [
        Finding(id="find_1", lane="MACRO", statement="Inflation moderate", observation_ids=["obs_1"])
    ]
    analysis = AnalysisBundle(
        thesis="t",
        claims=[Claim(id="claim_1", statement="Inflation is moderate", support_finding_ids=["find_1"])],
    )
    report = FinalReport(
        markdown_content="x",
        report_citations=[
            ReportCitation(
                index=1, claim_id="claim_1", finding_ids=["find_1"], observation_ids=["obs_1"]
            )
        ],
    )
    errs = assert_claim_finding_observation_lineage(analysis, findings, obs, report)
    assert not errs, errs

    # Fail build if claim lacks observation lineage
    bad = AnalysisBundle(
        thesis="t",
        claims=[Claim(id="claim_x", statement="orphan", support_finding_ids=[])],
    )
    errs2 = assert_claim_finding_observation_lineage(bad, findings, obs)
    assert errs2, "expected lineage failure for orphan claim"
    print("PASS test_lineage_unit")


async def test_live_fixtures(run_live: bool):
    if not run_live:
        print("SKIP live fixtures (pass --live to enable)")
        return
    init_agenthog()
    for fix in (SIMPLE_FIXTURE, TARIFF_POLICY_FIXTURE, COMPANY_COMPARE_FIXTURE, WEAK_EVIDENCE_FIXTURE):
        print(f"Running fixture {fix['name']}...")
        session = await _run_one(fix["query"])
        print(f"  status={session.status}")
        if session.analysis_json:
            analysis = AnalysisBundle.model_validate(json.loads(session.analysis_json))
            assert analysis.claims, "expected claims"
            for c in analysis.claims:
                assert c.support_finding_ids, f"claim {c.id} missing findings"
        if fix is WEAK_EVIDENCE_FIXTURE and session.critique_json:
            critique = json.loads(session.critique_json)
            assert critique.get("required_hedges") or critique.get("overall_confidence", 1) < 0.7
        print(f"PASS fixture {fix['name']}")


async def main():
    test_policy_tiers_unit()
    test_lineage_unit()
    await test_live_fixtures("--live" in sys.argv)
    print("All offline checks passed.")


if __name__ == "__main__":
    asyncio.run(main())
