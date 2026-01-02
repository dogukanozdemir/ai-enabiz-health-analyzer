from typing import List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.blood_test import TestCategory, BloodTest
from app.services.llm_service import LLMService


class TestCategorizer:
    """Service for categorizing blood tests using LLM"""
    
    def __init__(self, db: AsyncSession, llm_service: LLMService):
        self.db = db
        self.llm_service = llm_service
    
    async def get_or_create_category(self, category_name: str) -> TestCategory:
        """Get existing category or create new one"""
        result = await self.db.execute(
            select(TestCategory).where(TestCategory.name == category_name)
        )
        category = result.scalar_one_or_none()
        
        if not category:
            category = TestCategory(
                name=category_name,
                created_by="llm"
            )
            self.db.add(category)
            await self.db.flush()
        
        return category
    
    async def categorize_uncategorized_tests(self) -> int:
        """
        Find all uncategorized tests and categorize them using LLM
        
        Returns:
            Number of tests categorized
        """
        # Get all unique test names without categories
        result = await self.db.execute(
            select(BloodTest.test_name)
            .where(BloodTest.category_id.is_(None))
            .distinct()
        )
        uncategorized_tests = [row[0] for row in result.all()]
        
        if not uncategorized_tests:
            return 0
        
        # Get categorization from LLM
        categorization = await self.llm_service.categorize_tests(uncategorized_tests)
        
        # Apply categorization
        categorized_count = 0
        for test_name, category_name in categorization.items():
            # Get or create category
            category = await self.get_or_create_category(category_name)
            
            # Update all tests with this name
            result = await self.db.execute(
                select(BloodTest).where(
                    BloodTest.test_name == test_name,
                    BloodTest.category_id.is_(None)
                )
            )
            tests = result.scalars().all()
            
            for test in tests:
                test.category_id = category.id
                categorized_count += 1
        
        await self.db.commit()
        return categorized_count
    
    async def recategorize_all_tests(self) -> int:
        """
        Recategorize all tests (useful if you want to refresh categories)
        
        Returns:
            Number of tests recategorized
        """
        # Get all unique test names
        result = await self.db.execute(
            select(BloodTest.test_name).distinct()
        )
        all_test_names = [row[0] for row in result.all()]
        
        if not all_test_names:
            return 0
        
        # Get fresh categorization from LLM
        categorization = await self.llm_service.categorize_tests(all_test_names)
        
        # Apply categorization
        recategorized_count = 0
        for test_name, category_name in categorization.items():
            # Get or create category
            category = await self.get_or_create_category(category_name)
            
            # Update all tests with this name
            result = await self.db.execute(
                select(BloodTest).where(BloodTest.test_name == test_name)
            )
            tests = result.scalars().all()
            
            for test in tests:
                test.category_id = category.id
                recategorized_count += 1
        
        await self.db.commit()
        return recategorized_count
    
    async def get_all_categories(self) -> List[Dict]:
        """Get all categories with test counts"""
        result = await self.db.execute(select(TestCategory))
        categories = result.scalars().all()
        
        category_list = []
        for category in categories:
            # Count tests in this category
            count_result = await self.db.execute(
                select(BloodTest).where(BloodTest.category_id == category.id)
            )
            test_count = len(count_result.scalars().all())
            
            category_list.append({
                "id": category.id,
                "name": category.name,
                "description": category.description,
                "test_count": test_count,
                "created_by": category.created_by
            })
        
        return category_list

