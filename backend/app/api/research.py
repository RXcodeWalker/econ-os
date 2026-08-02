import uuid
import json
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.db.database import get_db
from app.db.models import ResearchSession
from app.api.stream_manager import stream_manager
from app.orchestrator.runner import run_research_pipeline

router = APIRouter()

class SubmitRequest(BaseModel):
    query: str

class SubmitResponse(BaseModel):
    session_id: str
    status: str

@router.post("/submit", response_model=SubmitResponse)
async def submit_research(req: SubmitRequest, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    session_id = f"sess_{uuid.uuid4().hex[:8]}"
    
    new_session = ResearchSession(
        id=session_id,
        query=req.query,
        status="PENDING"
    )
    db.add(new_session)
    await db.commit()
    
    stream_manager.init_session(session_id)
    
    # Pipeline opens its own DB session — do not pass the request-scoped one
    background_tasks.add_task(run_research_pipeline, session_id, req.query)
    
    return SubmitResponse(session_id=session_id, status="PENDING")

@router.get("/{session_id}/stream")
async def stream_research(session_id: str):
    return StreamingResponse(
        stream_manager.listen(session_id),
        media_type="text/event-stream"
    )

@router.get("/{session_id}/report")
async def get_report(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ResearchSession).filter(ResearchSession.id == session_id))
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    return {
        "session_id": session.id,
        "query": session.query,
        "status": session.status,
        "report": session.final_report,
        "citations": json.loads(session.citations) if session.citations else [],
        "macro_evidence": json.loads(session.macro_evidence) if session.macro_evidence else [],
        "market_evidence": json.loads(session.market_evidence) if session.market_evidence else [],
        "plan": json.loads(session.plan_json) if getattr(session, "plan_json", None) else None,
        "analysis": json.loads(session.analysis_json) if getattr(session, "analysis_json", None) else None,
        "critique": json.loads(session.critique_json) if getattr(session, "critique_json", None) else None,
    }
