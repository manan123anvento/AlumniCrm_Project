






# from sqlalchemy import Column, Integer, String, JSON, DateTime, ForeignKey
# from sqlalchemy.orm import relationship
# from sqlalchemy.sql import func
# # Ensure we import Base from the updated database.py
# from app.database import Base

# # 1. Parent Table: Static CSV Data (The Person)
# class Alumni(Base):
#     __tablename__ = "alumni"

#     id = Column(Integer, primary_key=True, index=True)
    
#     # Unique index ensures we don't create the same person twice
#     alumni_id = Column(String, unique=True, index=True)
#     full_name = Column(String, index=True)
#     grad_year = Column(String)
#     original_company = Column(String)

#     created_at = Column(DateTime(timezone=True), server_default=func.now())

#     # Relationship: One Alumni can have many Enrichment Results
#     enrichments = relationship("EnrichmentResult", back_populates="alumni")


# # 2. Child Table: Dynamic Enrichment Data (The Search Results)
# class EnrichmentResult(Base):
#     __tablename__ = "enrichment_results"

#     id = Column(Integer, primary_key=True, index=True)

#     # Foreign Key linking to the Alumni table
#     owner_id = Column(Integer, ForeignKey("alumni.id"))

#     # The merged/best data found during this specific run
#     found_role = Column(String, nullable=True)
#     found_company = Column(String, nullable=True)
#     linkedin_url = Column(String, nullable=True)

#     # Store the raw JSON for history/debugging
#     # Postgres handles this natively
#     raw_enrichment_data = Column(JSON, nullable=True)

#     created_at = Column(DateTime(timezone=True), server_default=func.now())

#     # Link back to parent
#     alumni = relationship("Alumni", back_populates="enrichments")




from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

# 1. Parent Table: The Person (Unchanged)
class Alumni(Base):
    __tablename__ = "alumni"

    id = Column(Integer, primary_key=True, index=True)
    
    # Unique index ensures we don't create the same person twice
    alumni_id = Column(String, unique=True, index=True)
    full_name = Column(String, index=True)
    grad_year = Column(String)
    original_company = Column(String)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship: One Alumni can have many Candidates (Search Results)
    candidates = relationship("EnrichmentCandidate", back_populates="alumni", cascade="all, delete-orphan")


# 2. Child Table: Normalized Search Results (Replaces the old JSON blob)
class EnrichmentCandidate(Base):
    __tablename__ = "enrichment_candidates"

    id = Column(Integer, primary_key=True, index=True)

    # Foreign Key linking to the Alumni table
    owner_id = Column(Integer, ForeignKey("alumni.id"))

    # Source of the data (e.g., "Grok", "Apify", "Google")
    source = Column(String, index=True)

    # Individual attributes extracted from the JSON
    full_name = Column(String, nullable=True)
    role = Column(String, nullable=True)
    company = Column(String, nullable=True)
    linkedin_url = Column(String, nullable=True)
    
    # Text is better for summaries as they can be long
    summary = Column(Text, nullable=True)
    
    # Tech stack stored as a string (e.g., "Java, Python, AWS")
    tech_stack = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Link back to parent
    alumni = relationship("Alumni", back_populates="candidates")