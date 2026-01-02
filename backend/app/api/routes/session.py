from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db
from app.models.session import EnabizSession
from datetime import datetime
import json

router = APIRouter(prefix="/api/session", tags=["session"])


class SessionCreate(BaseModel):
    session_data: dict
    user_identifier: str = None


class SessionResponse(BaseModel):
    id: int
    is_active: bool
    created_at: datetime
    user_identifier: str | None = None
    
    class Config:
        from_attributes = True


@router.post("/login", response_model=SessionResponse)
async def store_session(session: SessionCreate, db: AsyncSession = Depends(get_db)):
    """Store e-Nabız session data"""
    
    # Deactivate any existing active sessions
    result = await db.execute(
        select(EnabizSession).where(EnabizSession.is_active == 1)
    )
    active_sessions = result.scalars().all()
    for active_session in active_sessions:
        active_session.is_active = 0
    
    # Create new session
    new_session = EnabizSession(
        session_data=json.dumps(session.session_data),
        user_identifier=session.user_identifier,
        is_active=1
    )
    
    db.add(new_session)
    await db.commit()
    await db.refresh(new_session)
    
    return new_session


@router.get("/current", response_model=SessionResponse)
async def get_current_session(db: AsyncSession = Depends(get_db)):
    """Get current active session"""
    result = await db.execute(
        select(EnabizSession)
        .where(EnabizSession.is_active == 1)
        .order_by(EnabizSession.created_at.desc())
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="No active session found")
    
    return session


@router.delete("/logout")
async def logout_session(db: AsyncSession = Depends(get_db)):
    """Deactivate current session"""
    result = await db.execute(
        select(EnabizSession).where(EnabizSession.is_active == 1)
    )
    active_sessions = result.scalars().all()
    
    for session in active_sessions:
        session.is_active = 0
    
    await db.commit()
    
    return {"message": "Session deactivated"}

