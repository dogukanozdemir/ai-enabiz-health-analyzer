from typing import Dict, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.blood_test import BloodTest, TestCategory
from app.models.imaging import ImagingReport
from datetime import datetime
import json


class ExportService:
    """Service for exporting health data in LLM-friendly formats"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def export_all_data(self, format: str = "json", user_id: int = None) -> Dict:
        """
        Export all health data in structured format
        
        Args:
            format: "json" or "markdown"
            user_id: Filter data by user ID
            
        Returns:
            Structured health data
        """
        # Get patient summary
        patient_summary = await self._get_patient_summary(user_id)
        
        # Get blood tests by category
        tests_by_category = await self._get_tests_by_category(user_id)
        
        # Get trends
        trends = await self._get_test_trends(user_id)
        
        # Get out of range tests
        out_of_range = await self._get_out_of_range_tests(user_id)
        
        # Get imaging reports
        imaging_reports = await self._get_imaging_reports(user_id)
        
        data = {
            "exported_at": datetime.utcnow().isoformat(),
            "patient_summary": patient_summary,
            "blood_tests_by_category": tests_by_category,
            "trends": trends,
            "out_of_range_tests": out_of_range,
            "imaging_reports": imaging_reports
        }
        
        if format == "markdown":
            return self._convert_to_markdown(data)
        
        return data
    
    async def _get_patient_summary(self, user_id: int = None) -> Dict:
        """Get summary statistics"""
        # Count total tests
        query = select(func.count(BloodTest.id))
        if user_id:
            query = query.where(BloodTest.user_id == user_id)
        total_tests_result = await self.db.execute(query)
        total_tests = total_tests_result.scalar()
        
        # Count unique test types
        query = select(func.count(func.distinct(BloodTest.test_name)))
        if user_id:
            query = query.where(BloodTest.user_id == user_id)
        unique_tests_result = await self.db.execute(query)
        unique_tests = unique_tests_result.scalar()
        
        # Get date range
        query = select(func.min(BloodTest.test_date), func.max(BloodTest.test_date))
        if user_id:
            query = query.where(BloodTest.user_id == user_id)
        date_range_result = await self.db.execute(query)
        min_date, max_date = date_range_result.one()
        
        # Count imaging reports
        query = select(func.count(ImagingReport.id))
        if user_id:
            query = query.where(ImagingReport.user_id == user_id)
        imaging_count_result = await self.db.execute(query)
        imaging_count = imaging_count_result.scalar()
        
        return {
            "total_blood_tests": total_tests,
            "unique_test_types": unique_tests,
            "date_range": {
                "from": min_date.isoformat() if min_date else None,
                "to": max_date.isoformat() if max_date else None
            },
            "imaging_reports_count": imaging_count
        }
    
    async def _get_tests_by_category(self, user_id: int = None) -> Dict[str, List[Dict]]:
        """Get all blood tests grouped by category"""
        query = select(BloodTest, TestCategory).outerjoin(TestCategory)
        if user_id:
            query = query.where(BloodTest.user_id == user_id)
        query = query.order_by(BloodTest.test_date.desc())
        
        result = await self.db.execute(query)
        
        tests_by_category = {}
        
        for test, category in result.all():
            category_name = category.name if category else "Uncategorized"
            
            if category_name not in tests_by_category:
                tests_by_category[category_name] = []
            
            tests_by_category[category_name].append({
                "date": test.test_date.isoformat(),
                "test": test.test_name,
                "value": test.result_value,
                "value_numeric": test.result_value_numeric,
                "unit": test.result_unit,
                "reference": test.reference_range,
                "status": test.status,
                "hospital": test.hospital_name
            })
        
        return tests_by_category
    
    async def _get_test_trends(self, user_id: int = None) -> Dict[str, List[Dict]]:
        """Get trends for each test type"""
        # Get all unique test names
        query = select(BloodTest.test_name).distinct()
        if user_id:
            query = query.where(BloodTest.user_id == user_id)
        result = await self.db.execute(query)
        test_names = [row[0] for row in result.all()]
        
        trends = {}
        
        for test_name in test_names:
            # Get history for this test
            query = select(BloodTest).where(BloodTest.test_name == test_name)
            if user_id:
                query = query.where(BloodTest.user_id == user_id)
            query = query.order_by(BloodTest.test_date)
            
            history_result = await self.db.execute(query)
            history = history_result.scalars().all()
            
            if len(history) > 1:  # Only include if there are multiple data points
                trends[test_name] = [
                    {
                        "date": test.test_date.isoformat(),
                        "value": test.result_value_numeric,
                        "unit": test.result_unit,
                        "status": test.status
                    }
                    for test in history
                ]
        
        return trends
    
    async def _get_out_of_range_tests(self, user_id: int = None) -> List[Dict]:
        """Get all tests that are out of normal range"""
        query = select(BloodTest, TestCategory).outerjoin(TestCategory).where(BloodTest.status == "out_of_reference")
        if user_id:
            query = query.where(BloodTest.user_id == user_id)
        query = query.order_by(BloodTest.test_date.desc())
        
        result = await self.db.execute(query)
        
        out_of_range = []
        
        for test, category in result.all():
            out_of_range.append({
                "date": test.test_date.isoformat(),
                "category": category.name if category else "Uncategorized",
                "test": test.test_name,
                "value": test.result_value,
                "value_numeric": test.result_value_numeric,
                "unit": test.result_unit,
                "reference": test.reference_range,
                "hospital": test.hospital_name
            })
        
        return out_of_range
    
    async def _get_imaging_reports(self, user_id: int = None) -> List[Dict]:
        """Get all imaging reports"""
        query = select(ImagingReport)
        if user_id:
            query = query.where(ImagingReport.user_id == user_id)
        query = query.order_by(ImagingReport.report_date.desc())
        
        result = await self.db.execute(query)
        reports = result.scalars().all()
        
        return [
            {
                "date": report.report_date.isoformat(),
                "hospital": report.hospital_name,
                "type": report.imaging_type,
                "body_part": report.body_part,
                "description": report.description,
                "report_text": report.report_text,
                "findings": report.findings
            }
            for report in reports
        ]
    
    def _convert_to_markdown(self, data: Dict) -> str:
        """Convert JSON data to markdown format"""
        md = "# Health Data Export\n\n"
        md += f"Exported: {data['exported_at']}\n\n"
        
        # Summary
        md += "## Summary\n\n"
        summary = data['patient_summary']
        md += f"- Total Blood Tests: {summary['total_blood_tests']}\n"
        md += f"- Unique Test Types: {summary['unique_test_types']}\n"
        md += f"- Date Range: {summary['date_range']['from']} to {summary['date_range']['to']}\n"
        md += f"- Imaging Reports: {summary['imaging_reports_count']}\n\n"
        
        # Out of range tests
        md += "## Out of Range Tests\n\n"
        for test in data['out_of_range_tests']:
            md += f"- **{test['test']}** ({test['category']})\n"
            md += f"  - Date: {test['date']}\n"
            md += f"  - Value: {test['value']} {test['unit']}\n"
            md += f"  - Reference: {test['reference']}\n\n"
        
        # Tests by category
        md += "## Blood Tests by Category\n\n"
        for category, tests in data['blood_tests_by_category'].items():
            md += f"### {category}\n\n"
            for test in tests[:5]:  # Limit to 5 most recent per category
                md += f"- {test['date']}: {test['test']} = {test['value']} {test['unit']} ({test['status']})\n"
            md += "\n"
        
        # Imaging reports
        md += "## Imaging Reports\n\n"
        for report in data['imaging_reports']:
            md += f"### {report['date']} - {report['type']}\n"
            md += f"- Hospital: {report['hospital']}\n"
            md += f"- Body Part: {report['body_part']}\n"
            md += f"- Description: {report['description']}\n"
            if report['report_text']:
                md += f"- Findings: {report['report_text']}\n"
            md += "\n"
        
        return md

