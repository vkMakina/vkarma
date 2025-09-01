"""
Dynamic bindings routes
"""
import logging
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas import (
    DynamicBindingCreate, DynamicBindingUpdate, DynamicBindingResponse
)
from app.services.dynamic_elements import DynamicElementsService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/", response_model=DynamicBindingResponse)
async def create_dynamic_binding(
    binding_data: DynamicBindingCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create dynamic binding"""
    try:
        async with DynamicElementsService(db) as service:
            binding = await service.create_binding(
                deck_id=str(binding_data.deck_id),
                name=binding_data.name,
                source_type=binding_data.source_type,
                config=binding_data.config_json,
                refresh_policy=binding_data.refresh_policy
            )
            return binding
    except Exception as e:
        logger.error(f"Failed to create dynamic binding: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create binding: {str(e)}")


@router.get("/{binding_id}", response_model=DynamicBindingResponse)
async def get_dynamic_binding(
    binding_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get dynamic binding by ID"""
    async with DynamicElementsService(db) as service:
        binding = await service.get_binding(str(binding_id))
        if not binding:
            raise HTTPException(status_code=404, detail="Binding not found")
        return binding


@router.put("/{binding_id}", response_model=DynamicBindingResponse)
async def update_dynamic_binding(
    binding_id: UUID,
    binding_data: DynamicBindingUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update dynamic binding"""
    try:
        async with DynamicElementsService(db) as service:
            binding = await service.update_binding(
                binding_id=str(binding_id),
                name=binding_data.name,
                config=binding_data.config_json,
                refresh_policy=binding_data.refresh_policy,
                is_active=binding_data.is_active
            )
            return binding
    except Exception as e:
        logger.error(f"Failed to update dynamic binding: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to update binding: {str(e)}")


@router.delete("/{binding_id}")
async def delete_dynamic_binding(
    binding_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete dynamic binding"""
    try:
        async with DynamicElementsService(db) as service:
            await service.delete_binding(str(binding_id))
            return {"message": "Binding deleted successfully"}
    except Exception as e:
        logger.error(f"Failed to delete dynamic binding: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to delete binding: {str(e)}")


@router.get("/{binding_id}/preview")
async def preview_dynamic_binding(
    binding_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Preview dynamic binding data"""
    try:
        async with DynamicElementsService(db) as service:
            data = await service.fetch_data(str(binding_id))
            return data
    except Exception as e:
        logger.error(f"Failed to preview dynamic binding: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to preview binding: {str(e)}")


@router.post("/{binding_id}/refresh")
async def refresh_dynamic_binding(
    binding_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Manually refresh dynamic binding"""
    try:
        async with DynamicElementsService(db) as service:
            data = await service.fetch_data(str(binding_id))
            return {
                "message": "Binding refreshed successfully",
                "data": data
            }
    except Exception as e:
        logger.error(f"Failed to refresh dynamic binding: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to refresh binding: {str(e)}")


@router.get("/deck/{deck_id}")
async def list_deck_bindings(
    deck_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all bindings for a deck"""
    try:
        async with DynamicElementsService(db) as service:
            bindings = await service.list_bindings(str(deck_id))
            return {"bindings": bindings}
    except Exception as e:
        logger.error(f"Failed to list deck bindings: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to list bindings: {str(e)}")


@router.post("/deck/{deck_id}/refresh-all")
async def refresh_all_deck_bindings(
    deck_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Refresh all bindings for a deck"""
    try:
        async with DynamicElementsService(db) as service:
            results = await service.refresh_all_bindings(str(deck_id))
            return results
    except Exception as e:
        logger.error(f"Failed to refresh all deck bindings: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to refresh bindings: {str(e)}")


@router.get("/deck/{deck_id}/slide/{slide_id}/element/{element_id}/data")
async def get_element_data(
    deck_id: UUID,
    slide_id: str,
    element_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current data for a specific slide element"""
    try:
        async with DynamicElementsService(db) as service:
            data = await service.get_binding_data_for_slide(
                str(deck_id),
                slide_id,
                element_id
            )
            return data
    except Exception as e:
        logger.error(f"Failed to get element data: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get element data: {str(e)}")