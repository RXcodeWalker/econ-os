from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from app.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Incremental SQLite column adds for existing DBs
        def _migrate(sync_conn):
            cols = {
                row[1]
                for row in sync_conn.exec_driver_sql("PRAGMA table_info(sessions)").fetchall()
            }
            for col in ("plan_json", "analysis_json", "critique_json"):
                if col not in cols:
                    sync_conn.exec_driver_sql(f"ALTER TABLE sessions ADD COLUMN {col} TEXT")

        await conn.run_sync(_migrate)
