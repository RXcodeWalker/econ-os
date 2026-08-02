import asyncio
import json
from contextlib import contextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import AsyncSessionLocal
from app.db.models import ResearchSession
from app.api.stream_manager import stream_manager
from app.agents.planner import run_planner
from app.agents.economic import run_economic_agent
from app.agents.market import run_market_agent
from app.agents.analysis import run_analysis_agent
from app.agents.report_verifier import run_report_agent
from app.orchestrator.state import EconOSState


@contextmanager
def _traced_run(session_id: str):
    """Wrap the pipeline in an AgentHog task_run, no-op if tracing is unavailable."""
    try:
        import agenthog

        with agenthog.start_task_run(session_id=session_id, task_run_id=session_id):
            yield
    except Exception:
        yield


@contextmanager
def _stage_span(name: str):
    """Nest a named stage span under the active task_run; no-op if unavailable."""
    try:
        import agenthog

        with agenthog.start_span(name=name, kind="internal"):
            yield
    except Exception:
        yield


async def run_research_pipeline(session_id: str, query: str):
    with _traced_run(session_id):
        async with AsyncSessionLocal() as db:
            await _run_research_pipeline(session_id, query, db)


async def _run_research_pipeline(session_id: str, query: str, db: AsyncSession):
    state = EconOSState(session_id=session_id, query=query)

    try:
        await stream_manager.publish(session_id, {"type": "status", "node": "planner", "state": "RUNNING"})
        
        # 1. Planner
        with _stage_span("planner"):
            plan = await run_planner(query)
        state.plan = plan
        
        plan.macro_indicators = list(dict.fromkeys(plan.macro_indicators))
        plan.market_queries = list(dict.fromkeys(plan.market_queries))
        plan.target_tickers = list(dict.fromkeys(plan.target_tickers))
        
        await stream_manager.publish(session_id, {"type": "log", "message": f"Generated plan: intent is {plan.intent_category}"})
        await stream_manager.publish(session_id, {"type": "status", "node": "research", "state": "RUNNING"})

        # 2. Dynamic Research
        with _stage_span("research"):
            tasks = []
            if "ECONOMIC" in plan.required_agents:
                tasks.append(run_economic_agent(plan))
            else:
                async def dummy_macro(): return []
                tasks.append(dummy_macro())
                
            if "MARKET" in plan.required_agents:
                tasks.append(run_market_agent(plan))
            else:
                async def dummy_market(): return []
                tasks.append(dummy_market())
                
            macro_ev, market_ev = await asyncio.gather(*tasks)

        state.evidence = macro_ev + market_ev
        
        # Sort evidence by confidence
        state.evidence.sort(key=lambda x: x.confidence_score, reverse=True)
        
        await stream_manager.publish(session_id, {"type": "log", "message": f"Collected {len(state.evidence)} pieces of evidence."})
        await stream_manager.publish(session_id, {"type": "status", "node": "analysis", "state": "RUNNING"})

        # 3. Analysis
        with _stage_span("analysis"):
            analysis = await run_analysis_agent(query, state.evidence)
        state.analysis = analysis
        await stream_manager.publish(session_id, {"type": "log", "message": "Completed structured analysis"})
        await stream_manager.publish(session_id, {"type": "status", "node": "report", "state": "RUNNING"})

        # 4. Report Gen
        with _stage_span("report"):
            report_obj = await run_report_agent(query, analysis, state.evidence)
        state.final_report = report_obj.markdown_content
        state.citations = report_obj.citations
        state.status = "COMPLETED"
        
        # Save to DB
        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = state.status
            session.macro_evidence = json.dumps([e.model_dump() for e in macro_ev])
            session.market_evidence = json.dumps([e.model_dump() for e in market_ev])
            session.final_report = state.final_report
            session.citations = json.dumps(state.citations)
            await db.commit()
            
        await stream_manager.publish(session_id, {
            "type": "complete", 
            "report_markdown": state.final_report,
            "citations": state.citations,
            "evidence": [e.model_dump() for e in state.evidence]
        })

    except Exception as e:
        await stream_manager.publish(session_id, {"type": "error", "message": str(e)})
        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = "FAILED"
            await db.commit()
