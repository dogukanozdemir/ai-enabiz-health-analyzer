from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from app.database import get_db
from app.services.chat_service import chat_with_health_data, get_chat_history
from app.services.llm_service import LLMService
from app.services.user_service import get_user_by_id

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatMessageRequest(BaseModel):
    user_id: int
    message: str


class ChatMessageResponse(BaseModel):
    role: str
    message: str
    timestamp: str


class ChatResponse(BaseModel):
    response: str
    conversation_id: int | None = None


@router.post("/message", response_model=ChatResponse)
async def send_chat_message(
    request: ChatMessageRequest,
    db: AsyncSession = Depends(get_db)
):
    """Send a chat message and get AI response"""
    
    # Verify user exists
    user = await get_user_by_id(request.user_id, db)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Initialize LLM service
    try:
        llm_service = LLMService()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"LLM service initialization failed: {str(e)}"
        )
    
    # Get response
    try:
        response = await chat_with_health_data(
            user_id=request.user_id,
            message=request.message,
            db=db,
            llm_service=llm_service
        )
        
        return ChatResponse(response=response)
    except Exception as e:
        print(f"[CHAT API ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Chat processing failed: {str(e)}"
        )


@router.get("/history/{user_id}", response_model=list[ChatMessageResponse])
async def get_user_chat_history(
    user_id: int,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    """Get chat history for a user"""
    
    # Verify user exists
    user = await get_user_by_id(user_id, db)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    history = await get_chat_history(user_id, db, limit)
    return history

