from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.export_service import ExportService

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("")
async def export_data(
    format: str = "json",
    db: AsyncSession = Depends(get_db)
):
    """Export all health data in LLM-friendly format"""
    
    export_service = ExportService(db)
    data = await export_service.export_all_data(format=format)
    
    if format == "markdown":
        return PlainTextResponse(content=data, media_type="text/markdown")
    
    return JSONResponse(content=data)

