from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from app.database import Base


class User(Base):
    """User profiles for multi-user support"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    tc_kimlik = Column(String(11), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=True)  # Full name from e-Nabız
    created_at = Column(DateTime, default=datetime.utcnow)
    last_sync_at = Column(DateTime, nullable=True)

