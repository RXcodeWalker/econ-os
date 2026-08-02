from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.config import settings
from app.api.research import router as research_router
from app.db.database import init_db
from app.tracing import init_agenthog

init_agenthog()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    try:
        import agenthog
        agenthog.shutdown()
    except Exception:
        pass

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(research_router, prefix=f"{settings.API_V1_STR}/research", tags=["research"])

@app.get("/")
def read_root():
    return {"status": "ok", "message": f"{settings.PROJECT_NAME} API running"}
