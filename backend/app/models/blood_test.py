from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class TestCategory(Base):
    """Categories for grouping blood tests"""
    __tablename__ = "test_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(String(50), default="llm")  # "llm" or "manual"
    
    # Relationship
    blood_tests = relationship("BloodTest", back_populates="category")


class BloodTest(Base):
    """Individual blood test results"""
    __tablename__ = "blood_tests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    test_date = Column(DateTime, nullable=False, index=True)
    test_name = Column(String(500), nullable=False, index=True)
    test_name_normalized = Column(String(500), nullable=True, index=True)  # For grouping
    result_value = Column(String(255), nullable=True)  # String to handle ">1000" etc
    result_value_numeric = Column(Float, nullable=True)  # Parsed numeric value
    result_unit = Column(String(100), nullable=True)
    reference_range = Column(String(255), nullable=True)
    reference_min = Column(Float, nullable=True)
    reference_max = Column(Float, nullable=True)
    status = Column(String(50), nullable=True)  # "normal", "high", "low", "out_of_reference"
    hospital_name = Column(String(500), nullable=True)
    
    # Foreign key to category
    category_id = Column(Integer, ForeignKey("test_categories.id"), nullable=True)
    category = relationship("TestCategory", back_populates="blood_tests")
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    source_id = Column(String(255), nullable=True)  # ID from e-Nabız if available
    raw_data = Column(Text, nullable=True)  # Store raw HTML snippet for debugging

