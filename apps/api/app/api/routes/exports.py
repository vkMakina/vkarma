"""
Export routes
"""
import logging
from typing import Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.models import Deck
from app.schemas import ExportRequest, JobResponse
from app.services.job import JobService
from app.services.export import ExportService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/{deck_id}/export", response_model=JobResponse)
async def export_deck(
    deck_id: UUID,
    export_request: ExportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Export deck to various formats"""
    try:
        # Get deck data
        result = await db.execute(
            select(Deck).where(
                Deck.id == deck_id,
                Deck.project_id.in_(
                    select(Deck.project_id).where(Deck.project_id.in_(
                        # Get user's projects - simplified for now
                        select(Deck.project_id)
                    ))
                )
            )
        )
        deck = result.scalar_one_or_none()
        
        if not deck:
            raise HTTPException(status_code=404, detail="Deck not found")
        
        # Validate export request
        export_service = ExportService()
        deck_data = {
            'title': deck.title,
            'slides': deck.slide_ast_json or [],
            'outline': deck.outline_json
        }
        
        errors = await export_service.validate_export_request(
            deck_data,
            export_request.format,
            export_request.options or {}
        )
        
        if errors:
            raise HTTPException(status_code=400, detail=f"Export validation failed: {', '.join(errors)}")
        
        # Create export job
        job_service = JobService(db)
        payload = {
            'deck_id': str(deck_id),
            'deck_data': deck_data,
            'format': export_request.format,
            'options': export_request.options or {}
        }
        
        job = await job_service.create_job(
            user_id=str(current_user.id),
            job_type="export",
            payload=payload
        )
        
        return JobResponse(
            id=job.id,
            type=job.type,
            status=job.status,
            progress=job.progress,
            result=job.result,
            cost_tokens=job.cost_tokens,
            error=job.error,
            created_at=job.created_at,
            completed_at=job.completed_at
        )
        
    except Exception as e:
        logger.error(f"Export initiation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


@router.get("/{job_id}/status")
async def get_export_status(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get export job status"""
    job_service = JobService(db)
    
    job = await job_service.get_job(str(job_id), str(current_user.id))
    if not job:
        raise HTTPException(status_code=404, detail="Export job not found")
    
    return {
        "id": str(job.id),
        "status": job.status,
        "progress": job.progress,
        "result": job.result,
        "error": job.error,
        "created_at": job.created_at.isoformat(),
        "completed_at": job.completed_at.isoformat() if job.completed_at else None
    }


@router.get("/formats")
async def get_supported_formats(
    current_user: User = Depends(get_current_user),
):
    """Get supported export formats and their options"""
    export_service = ExportService()
    
    formats = export_service.get_supported_formats()
    format_info = {}
    
    for fmt in formats:
        format_info[fmt] = {
            'name': fmt.upper(),
            'description': f"Export to {fmt.upper()} format",
            'options': export_service.get_format_options(fmt)
        }
    
    return {
        "supported_formats": formats,
        "format_details": format_info
    }


@router.post("/{deck_id}/quick-export")
async def quick_export_deck(
    deck_id: UUID,
    format: str = "pptx",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Quick export for immediate download (synchronous)"""
    try:
        # Get deck data
        result = await db.execute(
            select(Deck).where(Deck.id == deck_id)
        )
        deck = result.scalar_one_or_none()
        
        if not deck:
            raise HTTPException(status_code=404, detail="Deck not found")
        
        # Prepare deck data
        deck_data = {
            'title': deck.title,
            'slides': deck.slide_ast_json or [],
            'outline': deck.outline_json
        }
        
        # Validate format
        export_service = ExportService()
        if format not in export_service.get_supported_formats():
            raise HTTPException(status_code=400, detail=f"Unsupported format: {format}")
        
        # Perform export
        result = await export_service.export_deck(deck_data, format, {})
        
        return result
        
    except Exception as e:
        logger.error(f"Quick export failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Quick export failed: {str(e)}")


@router.post("/preview")
async def preview_export(
    deck_data: Dict[str, Any],
    format: str = "pptx",
    options: Dict[str, Any] = None,
    current_user: User = Depends(get_current_user),
):
    """Preview export without saving (for testing)"""
    try:
        export_service = ExportService()
        
        # Validate request
        errors = await export_service.validate_export_request(
            deck_data,
            format,
            options or {}
        )
        
        if errors:
            raise HTTPException(status_code=400, detail=f"Validation failed: {', '.join(errors)}")
        
        # Return preview info (don't actually export)
        return {
            "format": format,
            "slide_count": len(deck_data.get('slides', [])),
            "estimated_size": "~2MB",  # Placeholder
            "options_applied": options or {},
            "validation": "passed"
        }
        
    except Exception as e:
        logger.error(f"Export preview failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Preview failed: {str(e)}")