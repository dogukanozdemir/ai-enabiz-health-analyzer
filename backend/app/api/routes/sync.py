from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db
from app.models.session import EnabizSession
from app.models.blood_test import BloodTest, TestCategory
from app.models.imaging import ImagingReport
from app.services.enabiz_scraper import EnabizScraper
from app.services.llm_service import LLMService
from app.services.test_categorizer import TestCategorizer
from app.services.user_service import get_or_create_user
import json

router = APIRouter(prefix="/api/data", tags=["sync"])


class SyncResponse(BaseModel):
    user_id: int
    user_name: str
    blood_tests_added: int
    imaging_reports_added: int
    tests_categorized: int
    message: str


@router.get("/sync", response_model=SyncResponse)
async def sync_data(db: AsyncSession = Depends(get_db)):
    """Fetch latest data from e-Nabız and store in database"""
    print("[SYNC] === SYNC STARTED ===")
    
    # Get active session
    result = await db.execute(
        select(EnabizSession)
        .where(EnabizSession.is_active == 1)
        .order_by(EnabizSession.created_at.desc())
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=400, detail="No active session. Please login first.")
    
    # Parse session data
    try:
        session_data = json.loads(session.session_data)
        print("[SYNC] Session data parsed successfully")
    except json.JSONDecodeError as e:
        print(f"[SYNC ERROR] Invalid session data: {e}")
        raise HTTPException(status_code=400, detail="Invalid session data")
    
    # Scrape data
    print("[SYNC] Starting scraper...")
    user = None
    try:
        async with EnabizScraper(session_data) as scraper:
            # First, fetch user info to identify/create user
            print("[SYNC] Fetching user profile info...")
            user_info = await scraper.fetch_user_info()
            
            if user_info.get("tc_kimlik"):
                user = await get_or_create_user(
                    tc_kimlik=user_info["tc_kimlik"],
                    name=user_info["name"],
                    db=db
                )
                # Associate session with user
                session.user_id = user.id
                await db.commit()
                print(f"[SYNC] User identified: {user.name} (ID: {user.id})")
            else:
                print("[SYNC WARNING] Could not extract TC Kimlik from session")
                # Create a fallback user with session-based identifier
                import hashlib
                # Use session ID as unique identifier
                session_hash = hashlib.md5(str(session.id).encode()).hexdigest()[:11]
                fallback_tc = f"99{session_hash}"[:11]  # Create a pseudo TC Kimlik
                
                print(f"[SYNC] Creating fallback user with identifier: {fallback_tc[:3]}****{fallback_tc[-2:]}")
                user = await get_or_create_user(
                    tc_kimlik=fallback_tc,
                    name=user_info.get("name") or f"User {session.id}",
                    db=db
                )
                # Associate session with user
                session.user_id = user.id
                await db.commit()
                print(f"[SYNC] Fallback user created: {user.name} (ID: {user.id})")
            
            print("[SYNC] Scraper initialized, fetching blood tests...")
            try:
                # Fetch blood tests
                blood_tests = await scraper.fetch_blood_tests()
                print(f"[SYNC] Fetched {len(blood_tests)} blood tests")
                
                # Check if session is expired (no data found and we got login page)
                if len(blood_tests) == 0:
                    # Try to detect if we're on login page - check for actual login form
                    import httpx
                    from bs4 import BeautifulSoup
                    test_response = await scraper.client.get("https://enabiz.gov.tr/Home/Tahlillerim")
                    soup = BeautifulSoup(test_response.text, 'lxml')
                    if soup.find('input', {'id': 'tridField'}) or soup.find('input', {'name': 'password'}):
                        print("[SYNC ERROR] Session expired - got login page")
                        raise HTTPException(
                            status_code=401, 
                            detail="Session expired. Please use the browser extension to capture a fresh session from e-Nabız."
                        )
                
                # Fetch imaging reports
                print("[SYNC] Fetching imaging reports...")
                imaging_reports = await scraper.fetch_imaging_reports()
                print(f"[SYNC] Fetched {len(imaging_reports)} imaging reports")
            except HTTPException:
                raise
            except Exception as e:
                print(f"[SYNC ERROR] Exception during fetch: {type(e).__name__}: {e}")
                import traceback
                traceback.print_exc()
                raise HTTPException(status_code=500, detail=f"Error fetching data: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[SYNC ERROR] Exception in scraper context: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error during sync: {str(e)}")
    
    # Store blood tests (associate with user)
    blood_tests_added = 0
    for test_data in blood_tests:
        # Add user_id to test data
        test_data['user_id'] = user.id
        
        # Check if test already exists for this user
        existing = await db.execute(
            select(BloodTest).where(
                BloodTest.user_id == user.id,
                BloodTest.test_date == test_data['test_date'],
                BloodTest.test_name == test_data['test_name']
            )
        )
        if existing.scalar_one_or_none():
            continue
        
        test = BloodTest(**test_data)
        db.add(test)
        blood_tests_added += 1
    
    # Store imaging reports (associate with user)
    imaging_reports_added = 0
    for report_data in imaging_reports:
        # Remove temporary fields that aren't in the model
        report_data_clean = {k: v for k, v in report_data.items() if k != 'order_id'}
        # Add user_id
        report_data_clean['user_id'] = user.id
        
        # Check if report already exists for this user
        existing = await db.execute(
            select(ImagingReport).where(
                ImagingReport.user_id == user.id,
                ImagingReport.report_date == report_data_clean['report_date'],
                ImagingReport.description == report_data_clean['description']
            )
        )
        if existing.scalar_one_or_none():
            continue
        
        report = ImagingReport(**report_data_clean)
        db.add(report)
        imaging_reports_added += 1
    
    await db.commit()
    
    # Categorize uncategorized tests using LLM (optional - skip if no API key or error)
    tests_categorized = 0
    try:
        from app.config import settings
        if settings.openai_api_key or settings.anthropic_api_key:
            llm_service = LLMService()
            categorizer = TestCategorizer(db, llm_service)
            tests_categorized = await categorizer.categorize_uncategorized_tests()
        else:
            print("[SYNC] Skipping LLM categorization - no API key configured")
    except Exception as e:
        print(f"[SYNC] LLM categorization failed (skipping): {e}")
        # Continue without categorization
    
    return SyncResponse(
        user_id=user.id,
        user_name=user.name,
        blood_tests_added=blood_tests_added,
        imaging_reports_added=imaging_reports_added,
        tests_categorized=tests_categorized,
        message=f"Successfully synced data for {user.name}: {blood_tests_added} new blood tests, {imaging_reports_added} new imaging reports"
    )

