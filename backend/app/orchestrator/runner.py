"""Cognitive graph orchestrator — policy, notebook, contracts, no agent blackboard."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Callable, Awaitable, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.acquisition.runtime import run_acquisition
from app.agents.analyst import run_analyst
from app.agents.company_interpreter import run_company_interpreter
from app.agents.critic import run_critic
from app.agents.macro_interpreter import run_macro_interpreter
from app.agents.markets_interpreter import run_markets_interpreter
from app.agents.planner import run_planner
from app.agents.policy_interpreter import run_policy_interpreter
from app.api.stream_manager import stream_manager
from app.db.database import AsyncSessionLocal
from app.db.models import ResearchSession
from app.orchestrator.gate import evaluate_sufficiency
from app.orchestrator.policy import clamp_plan_lanes, resolve_execution_policy
from app.orchestrator.projection import project_observations_to_evidence, split_macro_market_evidence
from app.orchestrator.report_template import lineage_is_complete, render_report
from app.orchestrator.state import (
    AnalystInput,
    ArtifactNotebook,
    CriticInput,
    CritiqueReport,
    ExecutionPolicy,
    InterpreterInput,
    Lane,
    PlannerInput,
    ReportInput,
    SemanticEvidenceRequest,
)
from app.runtime.memory import memory_store
from app.tracing import (
    log_artifact,
    log_eval,
    log_handoff,
    stage_span,
    traced_run,
)

logger = logging.getLogger(__name__)

T = TypeVar("T")

INTERPRETERS: dict[Lane, Callable[..., Awaitable]] = {
    "MACRO": run_macro_interpreter,
    "MARKETS": run_markets_interpreter,
    "POLICY": run_policy_interpreter,
    "COMPANY": run_company_interpreter,
}


class LLMBudgetExceeded(Exception):
    pass


async def _llm(notebook: ArtifactNotebook, policy: ExecutionPolicy, coro):
    if notebook.llm_calls >= policy.max_llm_calls:
        raise LLMBudgetExceeded(
            f"max_llm_calls={policy.max_llm_calls} exceeded (used={notebook.llm_calls})"
        )
    notebook.llm_calls += 1
    return await coro


async def _status(session_id: str, node: str, state: str = "RUNNING") -> None:
    await stream_manager.publish(session_id, {"type": "status", "node": node, "state": state})


async def _log(session_id: str, message: str) -> None:
    await stream_manager.publish(session_id, {"type": "log", "message": message})


async def run_research_pipeline(session_id: str, query: str, db: AsyncSession | None = None):
    """Public entry. Opens own DB session when db is None (API path)."""
    with traced_run(session_id):
        if db is not None:
            await _run_research_pipeline(session_id, query, db)
            return
        async with AsyncSessionLocal() as owned_db:
            await _run_research_pipeline(session_id, query, owned_db)


async def _run_research_pipeline(session_id: str, query: str, db: AsyncSession):
    notebook = ArtifactNotebook(session_id=session_id, query=query)
    policy = resolve_execution_policy(query)
    notebook.policy = policy

    # Memory hook (no-op when disabled)
    mem_ctx = memory_store.load_context(session_id, query)
    effective_query = query if not mem_ctx else f"{query}\n\n[memory]\n{mem_ctx}"

    try:
        # ---- Planner ----
        await _status(session_id, "planner", "RUNNING")
        with stage_span("agent.planner"):
            plan = await _llm(
                notebook,
                policy,
                run_planner(
                    PlannerInput(query=effective_query, prior_gap=None, policy_tier=policy.complexity)
                ),
            )
            # Re-resolve policy from planner complexity
            policy = resolve_execution_policy(query, plan.complexity)
            notebook.policy = policy
            plan.lanes = clamp_plan_lanes(plan.lanes, policy)
            plan.evidence_requests = [
                r for r in plan.evidence_requests if r.lane in policy.allowed_lanes
            ] or [
                SemanticEvidenceRequest(lane=plan.lanes[0], need=query)
            ]
            plan.sufficiency.required_lanes = [
                l for l in (plan.sufficiency.required_lanes or plan.lanes) if l in policy.allowed_lanes
            ]
            notebook.plans.append(plan)
            log_artifact("ResearchPlan", plan.model_dump())
        await _status(session_id, "planner", "COMPLETED")
        await _log(session_id, f"Plan: complexity={plan.complexity} lanes={plan.lanes}")
        log_handoff("agent.planner", "runtime.acquisition", summary=f"lanes={plan.lanes}")

        gap_hints: list[SemanticEvidenceRequest] = []
        requests = list(plan.evidence_requests)

        # ---- Acquisition + interpret loops ----
        while True:
            notebook.acquisition_loops += 1
            wave = notebook.acquisition_loops
            node = "acquisition"
            await _status(session_id, node, "RUNNING")
            with stage_span(f"runtime.acquisition_wave_{wave}"):
                apply_yoy = policy.complexity in ("STANDARD", "DEEP")
                obs = await run_acquisition(requests, policy, apply_yoy_transform=apply_yoy)
                notebook.append_observations(obs)
                log_artifact("RawObservations", {"count": len(obs), "wave": wave})
            await _status(session_id, node, "COMPLETED")
            await _log(session_id, f"Acquisition wave {wave}: {len(obs)} observations")
            log_handoff("runtime.acquisition", "agent.interpreters", summary=f"obs={len(obs)}")

            # Interpreters in parallel for active lanes
            await _status(session_id, "interpreters", "RUNNING")
            active_lanes = [l for l in plan.lanes if l in policy.allowed_lanes]
            interp_outputs = []
            gap_hints = []

            async def _run_lane(lane: Lane):
                lane_obs = [o for o in notebook.observations if o.lane == lane or (
                    lane == "POLICY" and o.lane == "MACRO" and o.family == "policy_backdrop"
                )]
                # COMPANY can also see MARKETS fundamentals for same entities
                if lane == "COMPANY":
                    lane_obs = [o for o in notebook.observations if o.lane in ("COMPANY", "MARKETS")]
                fn = INTERPRETERS[lane]
                span_name = f"agent.{lane.lower()}_interpreter"
                with stage_span(span_name):
                    out = await _llm(
                        notebook,
                        policy,
                        fn(
                            InterpreterInput(
                                query=query,
                                plan_slice={"lanes": plan.lanes, "sub_questions": plan.sub_questions, "lane": lane},
                                observations=lane_obs,
                            )
                        ),
                    )
                    # stamp lane on findings
                    for f in out.findings:
                        f.lane = lane
                        if not f.observation_ids and not f.unsupported and lane_obs:
                            f.observation_ids = [lane_obs[0].id]
                            f.unsupported = False
                        if not f.observation_ids:
                            f.unsupported = True
                    log_artifact("Findings", {"lane": lane, "count": len(out.findings)})
                    return out

            results = await asyncio.gather(*[_run_lane(l) for l in active_lanes]) if active_lanes else []
            for out in results:
                notebook.append_findings(out.findings)
                gap_hints.extend(out.gap_hints)

            await _status(session_id, "interpreters", "COMPLETED")
            await _log(session_id, f"Findings so far: {len(notebook.findings)}")

            # Sufficiency gate
            await _status(session_id, "sufficiency_gate", "RUNNING")
            with stage_span("runtime.sufficiency_gate"):
                gate = evaluate_sufficiency(
                    plan, notebook.observations, notebook.findings, policy, gap_hints
                )
                log_artifact("GateResult", {"passed": gate.passed, "reason": gate.gap.reason})
            await _status(session_id, "sufficiency_gate", "COMPLETED")

            if gate.passed:
                break
            if notebook.acquisition_loops >= policy.max_acquisition_loops:
                await _log(session_id, "Acquisition budget exhausted — proceeding best-effort")
                break

            # Gap planner
            await _status(session_id, "planner_gap", "RUNNING")
            with stage_span("agent.planner_gap"):
                gap_plan = await _llm(
                    notebook,
                    policy,
                    run_planner(
                        PlannerInput(
                            query=query,
                            prior_gap=gate.gap,
                            policy_tier=policy.complexity,
                        )
                    ),
                )
                gap_plan.lanes = clamp_plan_lanes(gap_plan.lanes or plan.lanes, policy)
                notebook.plans.append(gap_plan)
                requests = [
                    r for r in (gap_plan.evidence_requests or gate.gap.gap_hints)
                    if r.lane in policy.allowed_lanes
                ]
                log_artifact("GapPlan", {"requests": len(requests)})
            await _status(session_id, "planner_gap", "COMPLETED")
            log_handoff("agent.planner_gap", "runtime.acquisition", summary=f"gap_reqs={len(requests)}")
            if not requests:
                break

        # ---- Analyst ----
        await _status(session_id, "analyst", "RUNNING")
        with stage_span("agent.economic_analyst"):
            analysis = await _llm(
                notebook,
                policy,
                run_analyst(
                    AnalystInput(query=query, plan=plan, findings=notebook.findings)
                ),
            )
            notebook.analyses.append(analysis)
            log_artifact("AnalysisBundle", {"claims": [c.id for c in analysis.claims]})
        await _status(session_id, "analyst", "COMPLETED")
        log_handoff("agent.economic_analyst", "agent.contrarian_critic" if policy.run_critic else "runtime.report_template")

        # ---- Critic (optional by policy) ----
        critique: CritiqueReport
        if policy.run_critic:
            await _status(session_id, "critic", "RUNNING")
            with stage_span("agent.contrarian_critic"):
                critique = await _llm(
                    notebook,
                    policy,
                    run_critic(
                        CriticInput(
                            query=query,
                            plan=plan,
                            findings=notebook.findings,
                            analysis=analysis,
                        )
                    ),
                )
                # Critic reopen under DEEP
                if (
                    critique.must_reopen_research
                    and notebook.critic_reopens < policy.max_critic_reopens
                    and critique.gap_requests
                ):
                    notebook.critic_reopens += 1
                    await _log(session_id, "Critic requested reopen — one acquisition wave")
                    with stage_span("runtime.acquisition_wave_critic_reopen"):
                        extra = await run_acquisition(
                            [r for r in critique.gap_requests if r.lane in policy.allowed_lanes],
                            policy,
                        )
                        notebook.append_observations(extra)
                    # light re-interpret for requested lanes only
                    reopen_lanes = list({r.lane for r in critique.gap_requests if r.lane in policy.allowed_lanes})
                    for lane in reopen_lanes:
                        lane_obs = [o for o in notebook.observations if o.lane == lane]
                        fn = INTERPRETERS[lane]
                        with stage_span(f"agent.{lane.lower()}_interpreter"):
                            out = await _llm(
                                notebook,
                                policy,
                                fn(
                                    InterpreterInput(
                                        query=query,
                                        plan_slice={"lane": lane, "reopen": True},
                                        observations=lane_obs,
                                    )
                                ),
                            )
                            for f in out.findings:
                                f.lane = lane
                            notebook.append_findings(out.findings)
                    # re-run analyst + critic once
                    analysis = await _llm(
                        notebook,
                        policy,
                        run_analyst(AnalystInput(query=query, plan=plan, findings=notebook.findings)),
                    )
                    notebook.analyses.append(analysis)
                    critique = await _llm(
                        notebook,
                        policy,
                        run_critic(
                            CriticInput(
                                query=query,
                                plan=plan,
                                findings=notebook.findings,
                                analysis=analysis,
                            )
                        ),
                    )
                notebook.critiques.append(critique)
                log_artifact("CritiqueReport", critique.model_dump())
                log_eval("overall_confidence", critique.overall_confidence)
            await _status(session_id, "critic", "COMPLETED")
        else:
            # SIMPLE path: synthetic neutral critique
            await _status(session_id, "critic", "RUNNING")
            critique = CritiqueReport(
                required_hedges=[],
                claim_confidence={c.id: 0.6 for c in analysis.claims},
                overall_confidence=0.6,
                thought_process="Critic skipped (SIMPLE policy).",
            )
            notebook.critiques.append(critique)
            await _status(session_id, "critic", "COMPLETED")
            await _log(session_id, "Critic skipped (SIMPLE tier)")

        # ---- Report template ----
        await _status(session_id, "report", "RUNNING")
        with stage_span("runtime.report_template"):
            report = render_report(
                ReportInput(
                    query=query,
                    analysis=analysis,
                    critique=critique,
                    findings=notebook.findings,
                    observations=notebook.observations,
                )
            )
            notebook.reports.append(report)
            complete_lineage = lineage_is_complete(report, analysis, notebook.findings)
            log_artifact(
                "FinalReport",
                {
                    "confidence": critique.overall_confidence,
                    "lineage_complete": complete_lineage,
                    "llm_calls": notebook.llm_calls,
                },
            )
        await _status(session_id, "report", "COMPLETED")

        # Status / NEEDS_REVIEW
        if critique.overall_confidence < policy.low_confidence_threshold:
            high_sev = any(c.severity == "high" for c in critique.challenges)
            notebook.status = "NEEDS_REVIEW" if (high_sev or True) else "COMPLETED_LOW_CONFIDENCE"
            # Phase 4: always NEEDS_REVIEW below threshold
            notebook.status = "NEEDS_REVIEW"
        else:
            notebook.status = "COMPLETED"

        evidence = project_observations_to_evidence(notebook.observations, notebook.findings)
        macro_ev, market_ev = split_macro_market_evidence(evidence, notebook.observations)

        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = notebook.status
            session.macro_evidence = json.dumps(macro_ev)
            session.market_evidence = json.dumps(market_ev)
            session.final_report = report.markdown_content
            session.citations = json.dumps(report.citations)
            # optional extended JSON if columns exist
            for attr, val in (
                ("plan_json", plan.model_dump_json()),
                ("analysis_json", analysis.model_dump_json()),
                ("critique_json", critique.model_dump_json()),
            ):
                if hasattr(session, attr):
                    setattr(session, attr, val)
            await db.commit()

        memory_store.save_summary(
            session_id,
            summary=analysis.thesis[:300],
            meta={"confidence": critique.overall_confidence, "status": notebook.status},
        )

        await stream_manager.publish(
            session_id,
            {
                "type": "complete",
                "report_markdown": report.markdown_content,
                "citations": report.citations,
                "evidence": [e.model_dump() for e in evidence],
                "status": notebook.status,
                "confidence_summary": report.confidence_summary,
                "llm_calls": notebook.llm_calls,
            },
        )

    except LLMBudgetExceeded as e:
        await _log(session_id, str(e))
        await stream_manager.publish(session_id, {"type": "error", "message": str(e)})
        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = "FAILED_BUDGET"
            await db.commit()
    except Exception as e:
        logger.exception("Pipeline failed")
        await stream_manager.publish(session_id, {"type": "error", "message": str(e)})
        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = "FAILED"
            await db.commit()
