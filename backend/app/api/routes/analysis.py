from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.services.llm_service import LLMService
from app.services.export_service import ExportService
from app.models.analysis import AnalysisHistory
from app.models.blood_test import BloodTest
from datetime import datetime

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


class AnalysisRequest(BaseModel):
    analysis_type: str = "health_insights"
    test_name: Optional[str] = None
    user_id: int


class AnalysisResponse(BaseModel):
    analysis_type: str
    llm_provider: str
    response: str
    created_at: datetime


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_health_data(
    request: AnalysisRequest,
    db: AsyncSession = Depends(get_db)
):
    """Run LLM analysis on health data"""
    
    llm_service = LLMService()
    
    if request.analysis_type == "health_insights":
        # Get all health data for this specific user
        export_service = ExportService(db)
        health_data = await export_service.export_all_data(format="json", user_id=request.user_id)
        
        # Analyze with LLM
        analysis_result = await llm_service.analyze_health_trends(health_data)
        
    elif request.analysis_type == "test_trend" and request.test_name:
        # Get history for specific test for this user
        result = await db.execute(
            select(BloodTest)
            .where(BloodTest.test_name == request.test_name)
            .where(BloodTest.user_id == request.user_id)
            .order_by(BloodTest.test_date)
        )
        tests = result.scalars().all()
        
        if not tests:
            raise HTTPException(status_code=404, detail="No data found for this test")
        
        history = [
            {
                "date": test.test_date.isoformat(),
                "value": test.result_value_numeric,
                "unit": test.result_unit,
                "reference_range": test.reference_range,
                "status": test.status
            }
            for test in tests
        ]
        
        analysis_result = await llm_service.analyze_single_test_trend(
            request.test_name, history
        )
    
    else:
        raise HTTPException(status_code=400, detail="Invalid analysis type or missing test_name")
    
    # Store analysis in history with user_id
    analysis = AnalysisHistory(
        analysis_type=request.analysis_type,
        llm_provider=llm_service.provider,
        model_name=llm_service.model,
        response=analysis_result,
        user_id=request.user_id
    )
    db.add(analysis)
    await db.commit()
    await db.refresh(analysis)
    
    return AnalysisResponse(
        analysis_type=analysis.analysis_type,
        llm_provider=analysis.llm_provider,
        response=analysis.response,
        created_at=analysis.created_at
    )


@router.get("/history")
async def get_analysis_history(
    user_id: Optional[int] = None,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """Get previous analysis history for a user"""
    
    query = select(AnalysisHistory)
    
    # Filter by user_id if provided
    if user_id:
        query = query.where(AnalysisHistory.user_id == user_id)
    
    query = query.order_by(AnalysisHistory.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    analyses = result.scalars().all()
    
    return [
        {
            "id": analysis.id,
            "analysis_type": analysis.analysis_type,
            "llm_provider": analysis.llm_provider,
            "model_name": analysis.model_name,
            "response": analysis.response,
            "created_at": analysis.created_at.isoformat()
        }
        for analysis in analyses
    ]

