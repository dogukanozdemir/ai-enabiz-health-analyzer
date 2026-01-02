from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import List
from datetime import datetime, timedelta
from app.database import get_db
from app.models.blood_test import BloodTest, TestCategory
from app.models.imaging import ImagingReport

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


class OutOfRangeTest(BaseModel):
    test_name: str
    category_name: str
    result_value: str
    reference_range: str
    test_date: datetime
    status: str


class DashboardStats(BaseModel):
    total_tests: int
    total_imaging_reports: int
    out_of_range_count: int
    recent_tests_count: int
    categories_count: int


class DashboardStatus(BaseModel):
    stats: DashboardStats
    out_of_range_tests: List[OutOfRangeTest]
    recent_activity: List[dict]


@router.get("/status", response_model=DashboardStatus)
async def get_dashboard_status(user_id: int = None, db: AsyncSession = Depends(get_db)):
    """Get current health status and dashboard summary"""
    
    # Get total counts
    query_tests = select(func.count(BloodTest.id))
    if user_id:
        query_tests = query_tests.where(BloodTest.user_id == user_id)
    total_tests_result = await db.execute(query_tests)
    total_tests = total_tests_result.scalar()
    
    query_imaging = select(func.count(ImagingReport.id))
    if user_id:
        query_imaging = query_imaging.where(ImagingReport.user_id == user_id)
    total_imaging_result = await db.execute(query_imaging)
    total_imaging = total_imaging_result.scalar()
    
    categories_result = await db.execute(select(func.count(TestCategory.id)))
    categories_count = categories_result.scalar()
    
    # Get out of range tests count
    query_out_of_range = select(func.count(BloodTest.id)).where(BloodTest.status == "out_of_reference")
    if user_id:
        query_out_of_range = query_out_of_range.where(BloodTest.user_id == user_id)
    out_of_range_result = await db.execute(query_out_of_range)
    out_of_range_count = out_of_range_result.scalar()
    
    # Get recent tests (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    query_recent = select(func.count(BloodTest.id)).where(BloodTest.test_date >= thirty_days_ago)
    if user_id:
        query_recent = query_recent.where(BloodTest.user_id == user_id)
    recent_tests_result = await db.execute(query_recent)
    recent_tests_count = recent_tests_result.scalar()
    
    # Get out of range tests with details
    query_out_of_range_details = select(BloodTest, TestCategory).outerjoin(TestCategory).where(BloodTest.status == "out_of_reference")
    if user_id:
        query_out_of_range_details = query_out_of_range_details.where(BloodTest.user_id == user_id)
    query_out_of_range_details = query_out_of_range_details.order_by(BloodTest.test_date.desc()).limit(10)
    out_of_range_query = await db.execute(query_out_of_range_details)
    
    out_of_range_tests = []
    for test, category in out_of_range_query.all():
        out_of_range_tests.append(OutOfRangeTest(
            test_name=test.test_name,
            category_name=category.name if category else "Uncategorized",
            result_value=test.result_value or str(test.result_value_numeric),
            reference_range=test.reference_range or "N/A",
            test_date=test.test_date,
            status=test.status
        ))
    
    # Get recent activity (last 10 tests and imaging reports combined)
    query_recent_tests = select(BloodTest).order_by(BloodTest.test_date.desc()).limit(5)
    if user_id:
        query_recent_tests = query_recent_tests.where(BloodTest.user_id == user_id)
    recent_tests = await db.execute(query_recent_tests)
    
    query_recent_imaging = select(ImagingReport).order_by(ImagingReport.report_date.desc()).limit(5)
    if user_id:
        query_recent_imaging = query_recent_imaging.where(ImagingReport.user_id == user_id)
    recent_imaging = await db.execute(query_recent_imaging)
    
    recent_activity = []
    
    for test in recent_tests.scalars().all():
        recent_activity.append({
            "type": "blood_test",
            "date": test.test_date.isoformat(),
            "description": f"{test.test_name}: {test.result_value} {test.result_unit or ''}",
            "status": test.status
        })
    
    for report in recent_imaging.scalars().all():
        recent_activity.append({
            "type": "imaging",
            "date": report.report_date.isoformat(),
            "description": f"{report.imaging_type or 'Imaging'}: {report.description or report.body_part}",
            "status": "completed"
        })
    
    # Sort recent activity by date
    recent_activity.sort(key=lambda x: x['date'], reverse=True)
    recent_activity = recent_activity[:10]
    
    stats = DashboardStats(
        total_tests=total_tests,
        total_imaging_reports=total_imaging,
        out_of_range_count=out_of_range_count,
        recent_tests_count=recent_tests_count,
        categories_count=categories_count
    )
    
    return DashboardStatus(
        stats=stats,
        out_of_range_tests=out_of_range_tests,
        recent_activity=recent_activity
    )

