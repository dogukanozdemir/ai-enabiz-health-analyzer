from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.database import get_db
from app.models.imaging import ImagingReport

router = APIRouter(prefix="/api/imaging", tags=["imaging"])


class ImagingReportResponse(BaseModel):
    id: int
    report_date: datetime
    hospital_name: Optional[str]
    imaging_type: Optional[str]
    body_part: Optional[str]
    description: Optional[str]
    report_text: Optional[str]
    findings: Optional[str]
    image_available: int
    
    class Config:
        from_attributes = True


@router.get("", response_model=List[ImagingReportResponse])
async def get_imaging_reports(
    user_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    imaging_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get imaging reports with optional filters"""
    
    query = select(ImagingReport)
    
    # Filter by user_id if provided
    if user_id:
        query = query.where(ImagingReport.user_id == user_id)
    
    # Apply filters
    if start_date:
        start = datetime.fromisoformat(start_date)
        query = query.where(ImagingReport.report_date >= start)
    
    if end_date:
        end = datetime.fromisoformat(end_date)
        query = query.where(ImagingReport.report_date <= end)
    
    if imaging_type:
        query = query.where(ImagingReport.imaging_type == imaging_type)
    
    query = query.order_by(ImagingReport.report_date.desc())
    
    result = await db.execute(query)
    reports = result.scalars().all()
    
    return reports


@router.get("/{report_id}", response_model=ImagingReportResponse)
async def get_imaging_report(report_id: int, db: AsyncSession = Depends(get_db)):
    """Get specific imaging report by ID"""
    
    result = await db.execute(
        select(ImagingReport).where(ImagingReport.id == report_id)
    )
    report = result.scalar_one_or_none()
    
    if not report:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Report not found")
    
    return report

