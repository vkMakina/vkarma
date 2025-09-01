"""
AI generation routes
"""
import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.core.exceptions import NotFoundError, ValidationError
from app.models.user import User
from app.schemas import (
    OutlineGenerationRequest, SlideGenerationRequest, RewriteSlideRequest,
    JobResponse
)
from app.services.job import JobService
from app.services.slide_generation import SlideGenerationService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/outline", response_model=JobResponse)
async def generate_outline(
    request: OutlineGenerationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate presentation outline from topic or document"""
    job_service = JobService(db)
    
    # Prepare job payload
    payload = {
        "source": request.source,
        "source_type": "document" if request.source.startswith("ingest_") else "topic",
        "audience": request.audience,
        "tone": request.tone,
        "slide_count": request.slide_count,
        "language": request.language
    }
    
    # Create and start background job
    job = await job_service.create_job(
        user_id=str(current_user.id),
        job_type="outline_generation",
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


@router.post("/slides", response_model=JobResponse)
async def generate_slides(
    request: SlideGenerationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate slides from outline"""
    job_service = JobService(db)
    
    # Validate outline structure
    if not request.outline or "nodes" not in request.outline:
        raise HTTPException(status_code=400, detail="Invalid outline structure")
    
    # Prepare job payload
    payload = {
        "outline": request.outline,
        "template_id": str(request.template_id) if request.template_id else None,
        "brand_kit_id": str(request.brand_kit_id) if request.brand_kit_id else None
    }
    
    # Create and start background job
    job = await job_service.create_job(
        user_id=str(current_user.id),
        job_type="slide_generation",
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


@router.post("/rewrite", response_model=JobResponse)
async def rewrite_slide(
    request: RewriteSlideRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Rewrite slide content with AI"""
    job_service = JobService(db)
    
    # TODO: Get original slide content from deck
    # For now, using placeholder content
    original_content = "Placeholder slide content"
    
    # Prepare job payload
    payload = {
        "original_content": original_content,
        "instruction": request.instruction,
        "context": {
            "deck_id": str(request.deck_id),
            "slide_id": request.slide_id
        }
    }
    
    # Create and start background job
    job = await job_service.create_job(
        user_id=str(current_user.id),
        job_type="rewrite",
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


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job_status(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get AI job status"""
    job_service = JobService(db)
    
    job = await job_service.get_job(str(job_id), str(current_user.id))
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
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


@router.post("/slides/single")
async def generate_single_slide(
    content: str,
    slide_type: str = "content",
    template_id: Optional[UUID] = None,
    brand_kit_id: Optional[UUID] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a single slide from content (synchronous)"""
    try:
        slide_generation_service = SlideGenerationService()
        
        context = {
            "audience": "general",
            "tone": "professional",
            "language": "en"
        }
        
        slide_ast = await slide_generation_service.generate_single_slide(
            content=content,
            slide_type=slide_type,
            template_id=str(template_id) if template_id else None,
            brand_kit_id=str(brand_kit_id) if brand_kit_id else None,
            context=context
        )
        
        return {"slide": slide_ast}
        
    except Exception as e:
        logger.error(f"Single slide generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")