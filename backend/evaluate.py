import asyncio
import logging
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.db.models import Base, ResearchSession
from app.orchestrator.runner import run_research_pipeline
from app.tracing import init_agenthog
import uuid

logging.basicConfig(level=logging.INFO)

BENCHMARK_QUESTIONS = [
    "What is the impact of current US inflation on the tech sector?",
    "How are recent Federal Reserve interest rate decisions affecting the housing market?",
    "Compare the short-term outlook for NVDA and AMD given current semiconductor supply chain constraints.",
    "What are the downside risks of investing in European banking stocks right now?",
    "How does the rising cost of energy impact consumer discretionary spending?"
]

async def run_evaluation():
    init_agenthog()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    
    print("=== EconOS Reasoning Evaluation ===")
    
    for idx, question in enumerate(BENCHMARK_QUESTIONS):
        session_id = str(uuid.uuid4())
        print(f"\n[{idx+1}/{len(BENCHMARK_QUESTIONS)}] Evaluating: {question}")
        
        async with async_session() as db:
            session_entry = ResearchSession(id=session_id, query=question, status="INITIATED")
            db.add(session_entry)
            await db.commit()
            
            await run_research_pipeline(session_id, question, db)
            
            await db.refresh(session_entry)
            
            print(f"Status: {session_entry.status}")
            if session_entry.status == "COMPLETED":
                print("--- Analysis JSON Output ---")
                print("Analysis completed. Check logs for details.")
                print("--- Markdown Report Snippet ---")
                print(str(session_entry.final_report)[:500] + "...\n")
            else:
                print("Pipeline failed.")
                
if __name__ == "__main__":
    asyncio.run(run_evaluation())
