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
    try:
        # Publish init
        await stream_manager.publish(session_id, {"type": "status", "node": "planner", "state": "RUNNING"})
        
        # 1. Planner
        plan = await run_planner(query)
        await stream_manager.publish(session_id, {"type": "log", "message": f"Generated plan targeting {plan.focus_areas}"})
        await stream_manager.publish(session_id, {"type": "status", "node": "research", "state": "RUNNING"})

        # 2 & 3. Parallel Research
        macro_task = run_economic_agent(plan)
        market_task = run_market_agent(plan)
        
        macro_data, market_data = await asyncio.gather(macro_task, market_task)
        await stream_manager.publish(session_id, {"type": "log", "message": f"Collected {len(macro_data)} macro points and {len(market_data)} market points"})
        await stream_manager.publish(session_id, {"type": "status", "node": "analysis", "state": "RUNNING"})

        # 4. Analysis
        analysis = await run_analysis_agent(query, macro_data, market_data)
        await stream_manager.publish(session_id, {"type": "log", "message": "Completed integrated risk and synthesis analysis"})
        await stream_manager.publish(session_id, {"type": "status", "node": "report", "state": "RUNNING"})

        # 5. Report Gen
        report_markdown, citations = await run_report_agent(query, analysis, macro_data, market_data)
        
        # Save to DB
        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = "COMPLETED"
            session.macro_evidence = json.dumps([m.model_dump() for m in macro_data])
            session.market_evidence = json.dumps([m.model_dump() for m in market_data])
            session.final_report = report_markdown
            session.citations = json.dumps(citations)
            await db.commit()
            
        await stream_manager.publish(session_id, {
            "type": "complete", 
            "report_markdown": report_markdown,
            "citations": citations
        })

    except Exception as e:
        await stream_manager.publish(session_id, {"type": "error", "message": str(e)})
        session = await db.get(ResearchSession, session_id)
        if session:
            session.status = "FAILED"
            await db.commit()
