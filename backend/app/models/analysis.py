from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from datetime import datetime
from app.database import Base


class AnalysisHistory(Base):
    """Store LLM analysis results"""
    __tablename__ = "analysis_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    analysis_type = Column(String(100), nullable=False)  # "categorization", "health_insights", "trend_analysis"
    llm_provider = Column(String(50), nullable=False)  # "openai" or "anthropic"
    model_name = Column(String(100), nullable=True)  # e.g., "gpt-4", "claude-3-opus"
    prompt = Column(Text, nullable=True)  # The prompt sent to LLM
    response = Column(Text, nullable=False)  # LLM response
    analysis_metadata = Column(Text, nullable=True)  # JSON string with additional context
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    tokens_used = Column(Integer, nullable=True)
    cost_estimate = Column(String(50), nullable=True)

