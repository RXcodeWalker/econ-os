import asyncio
import json
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import ResearchSession
from app.api.stream_manager import stream_manager
from app.agents.planner import run_planner
from app.agents.economic import run_economic_agent
from app.agents.market import run_market_agent
from app.agents.analysis import run_analysis_agent
from app.agents.report_verifier import run_report_agent
from app.orchestrator.state import EconOSState

async def run_research_pipeline(session_id: str, query: str, db: AsyncSession):
    # Initialize deterministic state tracking
    state = EconOSState(session_id=session_id, query=query)
    
    try:
        # Publish init
        await stream_manager.publish(session_id, {"type": "status", "node": "planner", "state": "RUNNING"})
        
        # 1. Planner
        plan = await run_planner(query)
        state.plan = plan
        
        # Deduplicate tool queries to cache/prevent duplicate fetches
        plan.fred_series_to_check = list(dict.fromkeys(plan.fred_series_to_check))
        plan.news_queries = list(dict.fromkeys(plan.news_queries))
        
        await stream_manager.publish(session_id, {"type": "log", "message": f"Generated plan targeting {plan.focus_areas}"})
        await stream_manager.publish(session_id, {"type": "status", "node": "research", "state": "RUNNING"})

        # 2 & 3. Parallel Research
        macro_task = run_economic_agent(plan)
        market_task = run_market_agent(plan)
        
        macro_data, market_data = await asyncio.gather(macro_task, market_task)
        state.macro_data = macro_data
        state.market_data = market_data
        
        await stream_manager.publish(session_id, {"type": "log", "message": f"Collected {len(macro_data)} macro points and {len(market_data)} market points"})
        await stream_manager.publish(session_id, {"type": "status", "node": "analysis", "state": "RUNNING"})

        # 4. Analysis
        analysis = await run_analysis_agent(query, macro_data, market_data)
        state.analysis = analysis
        await stream_manager.publish(session_id, {"type": "log", "message": "Completed integrated risk and synthesis analysis"})
        await stream_manager.publish(session_id, {"type": "status", "node": "report", "state": "RUNNING"})

        # 5. Report Gen
        report_markdown, citations = await run_report_agent(query, analysis, macro_data, market_data)
        state.final_report = report_markdown
        state.citations = citations
        state.status = "COMPLETED"
        
        # Save to DB
        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = state.status
            session.macro_evidence = json.dumps([m.model_dump() for m in state.macro_data])
            session.market_evidence = json.dumps([m.model_dump() for m in state.market_data])
            session.final_report = state.final_report
            session.citations = json.dumps(state.citations)
            await db.commit()
            
        await stream_manager.publish(session_id, {
            "type": "complete", 
            "report_markdown": state.final_report,
            "citations": state.citations
        })

    except Exception as e:
        await stream_manager.publish(session_id, {"type": "error", "message": str(e)})
        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = "FAILED"
            await db.commit()
