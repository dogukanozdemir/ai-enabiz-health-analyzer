from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from datetime import datetime
from app.database import Base


class ImagingReport(Base):
    """Imaging/radiology reports"""
    __tablename__ = "imaging_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    report_date = Column(DateTime, nullable=False, index=True)
    hospital_name = Column(String(500), nullable=True)
    imaging_type = Column(String(255), nullable=True)  # e.g., "MR", "CT", "X-Ray"
    body_part = Column(String(255), nullable=True)  # e.g., "Knee", "Chest"
    description = Column(Text, nullable=True)  # Short description from list view
    report_text = Column(Text, nullable=True)  # Full report text
    findings = Column(Text, nullable=True)  # Extracted findings if structured
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    source_id = Column(String(255), nullable=True, index=True)  # ID from e-Nabız
    image_available = Column(Integer, default=0)  # Whether actual images are available
    raw_data = Column(Text, nullable=True)  # Store raw HTML for debugging

