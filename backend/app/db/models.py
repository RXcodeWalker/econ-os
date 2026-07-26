from sqlalchemy import Column, String, Text, Boolean, DateTime
from sqlalchemy.sql import func
from app.db.database import Base

class ResearchSession(Base):
    __tablename__ = "sessions"

    id = Column(String(64), primary_key=True, index=True)
    query = Column(Text, nullable=False)
    status = Column(String(32), default="INITIATED")
    
    # Store JSON strings for MVP simplicity
    macro_evidence = Column(Text, nullable=True)
    market_evidence = Column(Text, nullable=True)
    final_report = Column(Text, nullable=True)
    citations = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
