from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.database import get_db
from app.models.blood_test import BloodTest, TestCategory

router = APIRouter(prefix="/api/tests", tags=["tests"])


class TestResponse(BaseModel):
    id: int
    test_date: datetime
    test_name: str
    result_value: Optional[str]
    result_value_numeric: Optional[float]
    result_unit: Optional[str]
    reference_range: Optional[str]
    status: Optional[str]
    hospital_name: Optional[str]
    category_name: Optional[str]
    
    class Config:
        from_attributes = True


class CategoryResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    test_count: int


class TestTrendResponse(BaseModel):
    test_name: str
    history: List[dict]


@router.get("", response_model=List[TestResponse])
async def get_tests(
    user_id: Optional[int] = None,
    category: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get blood tests with optional filters"""
    
    query = select(BloodTest, TestCategory).outerjoin(TestCategory)
    
    # Filter by user_id if provided
    if user_id:
        query = query.where(BloodTest.user_id == user_id)
    
    # Apply filters
    if category:
        query = query.where(TestCategory.name == category)
    
    if start_date:
        start = datetime.fromisoformat(start_date)
        query = query.where(BloodTest.test_date >= start)
    
    if end_date:
        end = datetime.fromisoformat(end_date)
        query = query.where(BloodTest.test_date <= end)
    
    if status:
        query = query.where(BloodTest.status == status)
    
    query = query.order_by(BloodTest.test_date.desc())
    
    result = await db.execute(query)
    
    tests = []
    for test, category in result.all():
        test_dict = {
            "id": test.id,
            "test_date": test.test_date,
            "test_name": test.test_name,
            "result_value": test.result_value,
            "result_value_numeric": test.result_value_numeric,
            "result_unit": test.result_unit,
            "reference_range": test.reference_range,
            "status": test.status,
            "hospital_name": test.hospital_name,
            "category_name": category.name if category else None
        }
        tests.append(TestResponse(**test_dict))
    
    return tests


@router.get("/grouped")
async def get_tests_grouped(user_id: Optional[int] = None, db: AsyncSession = Depends(get_db)):
    """Get blood tests grouped by category"""
    
    query = select(BloodTest, TestCategory).outerjoin(TestCategory)
    
    # Filter by user_id if provided
    if user_id:
        query = query.where(BloodTest.user_id == user_id)
    
    # Order by date descending
    query = query.order_by(BloodTest.test_date.desc())
    
    result = await db.execute(query)
    
    # Group tests by category
    grouped = {}
    for test, category in result.all():
        category_name = category.name if category else "Uncategorized"
        
        if category_name not in grouped:
            grouped[category_name] = []
        
        test_dict = {
            "id": test.id,
            "test_date": test.test_date.isoformat(),
            "test_name": test.test_name,
            "result_value": test.result_value,
            "result_value_numeric": test.result_value_numeric,
            "result_unit": test.result_unit,
            "reference_range": test.reference_range,
            "status": test.status,
            "hospital_name": test.hospital_name,
            "category_name": category_name
        }
        grouped[category_name].append(test_dict)
    
    return grouped


@router.get("/categories", response_model=List[CategoryResponse])
async def get_categories(db: AsyncSession = Depends(get_db)):
    """Get all test categories with test counts"""
    
    result = await db.execute(select(TestCategory))
    categories = result.scalars().all()
    
    category_list = []
    for category in categories:
        # Count tests in this category
        count_result = await db.execute(
            select(func.count(BloodTest.id)).where(BloodTest.category_id == category.id)
        )
        test_count = count_result.scalar()
        
        category_list.append(CategoryResponse(
            id=category.id,
            name=category.name,
            description=category.description,
            test_count=test_count
        ))
    
    return category_list


@router.get("/history/{test_name}", response_model=TestTrendResponse)
async def get_test_history(test_name: str, user_id: Optional[int] = None, db: AsyncSession = Depends(get_db)):
    """Get historical data for a specific test"""
    
    query = select(BloodTest).where(BloodTest.test_name == test_name)
    
    # Filter by user_id if provided
    if user_id:
        query = query.where(BloodTest.user_id == user_id)
    
    query = query.order_by(BloodTest.test_date)
    
    result = await db.execute(query)
    tests = result.scalars().all()
    
    history = [
        {
            "date": test.test_date.isoformat(),
            "value": test.result_value_numeric,
            "value_str": test.result_value,
            "unit": test.result_unit,
            "status": test.status,
            "reference_range": test.reference_range,
            "reference_min": test.reference_min,
            "reference_max": test.reference_max
        }
        for test in tests
    ]
    
    return TestTrendResponse(test_name=test_name, history=history)


@router.get("/grouped/by-category")
async def get_tests_grouped_by_category(db: AsyncSession = Depends(get_db)):
    """Get all tests grouped by category"""
    
    result = await db.execute(
        select(BloodTest, TestCategory)
        .outerjoin(TestCategory)
        .order_by(BloodTest.test_date.desc())
    )
    
    grouped = {}
    
    for test, category in result.all():
        category_name = category.name if category else "Uncategorized"
        
        if category_name not in grouped:
            grouped[category_name] = []
        
        grouped[category_name].append({
            "id": test.id,
            "test_date": test.test_date.isoformat(),
            "test_name": test.test_name,
            "result_value": test.result_value,
            "result_value_numeric": test.result_value_numeric,
            "result_unit": test.result_unit,
            "reference_range": test.reference_range,
            "status": test.status,
            "hospital_name": test.hospital_name
        })
    
    return grouped

