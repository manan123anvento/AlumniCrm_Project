from sqlalchemy import Column, Integer, String, JSON, DateTime
from sqlalchemy.sql import func
from app.database import Base  

class Alumni(Base):
    __tablename__ = "alumni"

    id = Column(Integer, primary_key=True, index=True)
    alumni_id = Column(String, index=True)
    full_name = Column(String, index=True)
    grad_year = Column(String)
    original_company = Column(String)

    # Enriched Data
    current_role = Column(String, nullable=True)
    current_company = Column(String, nullable=True)
    current_location = Column(String, nullable=True)
    linkedin_url = Column(String, nullable=True)
    
    raw_enrichment_data = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())