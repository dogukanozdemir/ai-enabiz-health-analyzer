from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models.user import User
from app.models.blood_test import BloodTest
from app.models.imaging import ImagingReport
from app.models.analysis import AnalysisHistory
from app.models.session import EnabizSession
from app.models.chat import ChatSession, ChatMessage
from datetime import datetime
from typing import Optional


async def get_or_create_user(tc_kimlik: str, name: str, db: AsyncSession) -> User:
    """
    Get existing user or create new one based on TC Kimlik
    
    Args:
        tc_kimlik: Turkish ID number (11 digits)
        name: Full name from e-Nabız
        db: Database session
        
    Returns:
        User object
    """
    # Check if user exists
    result = await db.execute(
        select(User).where(User.tc_kimlik == tc_kimlik)
    )
    user = result.scalar_one_or_none()
    
    if user:
        # Update last sync time and name if changed
        user.last_sync_at = datetime.utcnow()
        if name and user.name != name:
            user.name = name
        await db.commit()
        await db.refresh(user)
        print(f"[USER SERVICE] Found existing user: {user.name} (ID: {user.id})")
        return user
    
    # Create new user
    user = User(
        tc_kimlik=tc_kimlik,
        name=name,
        last_sync_at=datetime.utcnow()
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    print(f"[USER SERVICE] Created new user: {user.name} (ID: {user.id})")
    return user


async def delete_user_data(user_id: int, db: AsyncSession) -> dict:
    """
    Delete all data associated with a user
    
    Args:
        user_id: User ID to delete data for
        db: Database session
        
    Returns:
        Dict with counts of deleted records
    """
    counts = {
        "blood_tests": 0,
        "imaging_reports": 0,
        "analysis_history": 0,
        "chat_messages": 0,
        "chat_sessions": 0,
        "sessions": 0
    }
    
    # Delete blood tests
    result = await db.execute(
        delete(BloodTest).where(BloodTest.user_id == user_id)
    )
    counts["blood_tests"] = result.rowcount
    
    # Delete imaging reports
    result = await db.execute(
        delete(ImagingReport).where(ImagingReport.user_id == user_id)
    )
    counts["imaging_reports"] = result.rowcount
    
    # Delete analysis history
    result = await db.execute(
        delete(AnalysisHistory).where(AnalysisHistory.user_id == user_id)
    )
    counts["analysis_history"] = result.rowcount
    
    # Delete chat messages
    result = await db.execute(
        delete(ChatMessage).where(ChatMessage.user_id == user_id)
    )
    counts["chat_messages"] = result.rowcount
    
    # Delete chat sessions
    result = await db.execute(
        delete(ChatSession).where(ChatSession.user_id == user_id)
    )
    counts["chat_sessions"] = result.rowcount
    
    # Delete sessions
    result = await db.execute(
        delete(EnabizSession).where(EnabizSession.user_id == user_id)
    )
    counts["sessions"] = result.rowcount
    
    await db.commit()
    
    print(f"[USER SERVICE] Deleted data for user {user_id}: {counts}")
    return counts


async def get_all_users(db: AsyncSession) -> list[dict]:
    """
    Get all users with masked TC Kimlik
    
    Args:
        db: Database session
        
    Returns:
        List of user dicts with masked TC
    """
    result = await db.execute(select(User))
    users = result.scalars().all()
    
    user_list = []
    for user in users:
        # Mask TC Kimlik (show only last 4 digits)
        masked_tc = "*******" + user.tc_kimlik[-4:] if user.tc_kimlik else "Unknown"
        
        user_list.append({
            "id": user.id,
            "tc_kimlik_masked": masked_tc,
            "name": user.name,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "last_sync_at": user.last_sync_at.isoformat() if user.last_sync_at else None
        })
    
    return user_list


async def get_user_by_id(user_id: int, db: AsyncSession) -> Optional[User]:
    """Get user by ID"""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    return result.scalar_one_or_none()

