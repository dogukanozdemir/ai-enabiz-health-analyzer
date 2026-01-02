from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from app.database import get_db
from app.services.user_service import get_all_users, delete_user_data, get_user_by_id

router = APIRouter(prefix="/api/users", tags=["users"])


class UserResponse(BaseModel):
    id: int
    tc_kimlik_masked: str
    name: str | None
    created_at: str | None
    last_sync_at: str | None


class DeleteResponse(BaseModel):
    success: bool
    message: str
    deleted_counts: dict


@router.get("/", response_model=list[UserResponse])
async def list_users(db: AsyncSession = Depends(get_db)):
    """Get all users with masked TC Kimlik"""
    users = await get_all_users(db)
    return users


@router.delete("/{user_id}/data", response_model=DeleteResponse)
async def delete_user_profile_data(
    user_id: int,
    confirm: bool = Query(False, description="Must be true to confirm deletion"),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete all data associated with a user profile
    Requires confirmation parameter
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Must confirm deletion by setting confirm=true"
        )
    
    # Check if user exists
    user = await get_user_by_id(user_id, db)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Delete all user data
    counts = await delete_user_data(user_id, db)
    
    total_deleted = sum(counts.values())
    
    return DeleteResponse(
        success=True,
        message=f"Successfully deleted {total_deleted} records for user {user.name}",
        deleted_counts=counts
    )

