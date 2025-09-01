"""
Template management routes
"""
import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_optional_current_user
from app.models.user import User
from app.schemas import (
    TemplateCreate, TemplateUpdate, TemplateResponse,
    PaginationParams, PaginatedResponse
)
from app.services.template import TemplateService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=List[TemplateResponse])
async def get_templates(
    category: Optional[str] = Query(None, description="Filter by category"),
    public_only: bool = True,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get templates"""
    template_service = TemplateService(db)
    
    organization_id = str(current_user.organization_id) if current_user else None
    
    templates = await template_service.list_templates(
        organization_id=organization_id,
        category=category,
        is_public=public_only
    )
    
    return templates


@router.post("/", response_model=TemplateResponse)
async def create_template(
    template_data: TemplateCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new template"""
    # Placeholder implementation - would create in database
    raise HTTPException(status_code=501, detail="Template creation not yet implemented")


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: UUID,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get template by ID"""
    template_service = TemplateService(db)
    
    template = await template_service.get_template(str(template_id))
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return template


@router.put("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: UUID,
    template_data: TemplateUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update template"""
    # Placeholder implementation - would update in database
    raise HTTPException(status_code=501, detail="Template update not yet implemented")


@router.delete("/{template_id}")
async def delete_template(
    template_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete template"""
    # Placeholder implementation - would delete from database
    raise HTTPException(status_code=501, detail="Template deletion not yet implemented")


@router.post("/validate")
async def validate_template(
    template_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Validate template structure"""
    template_service = TemplateService(db)
    
    errors = await template_service.validate_template(template_data)
    
    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


@router.post("/apply")
async def apply_template_to_slides(
    slides: List[dict],
    template_id: Optional[UUID] = None,
    brand_kit_id: Optional[UUID] = None,
    options: Optional[dict] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Apply template and brand kit to slides"""
    template_service = TemplateService(db)
    
    try:
        styled_slides = await template_service.apply_template_to_slides(
            slides=slides,
            template_id=str(template_id) if template_id else None,
            brand_kit_id=str(brand_kit_id) if brand_kit_id else None,
            options=options or {}
        )
        
        return {"slides": styled_slides}
        
    except Exception as e:
        logger.error(f"Template application failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Template application failed: {str(e)}")


@router.post("/create-from-slides")
async def create_template_from_slides(
    slides: List[dict],
    name: str,
    category: str = "custom",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create template from existing slides"""
    template_service = TemplateService(db)
    
    try:
        template_data = await template_service.create_template_from_slides(
            slides=slides,
            name=name,
            category=category,
            organization_id=str(current_user.organization_id)
        )
        
        return template_data
        
    except Exception as e:
        logger.error(f"Template creation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Template creation failed: {str(e)}")