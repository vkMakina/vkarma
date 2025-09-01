"""
Organization management routes
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas import (
    OrganizationCreate, OrganizationUpdate, OrganizationResponse,
    UserResponse, PaginationParams
)
from app.services.organization import OrganizationService

router = APIRouter()


@router.get("/me", response_model=OrganizationResponse)
async def get_my_organization(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    """Get current user's organization"""
    service = OrganizationService(db)
    org = await service.get_organization_by_id(current_user.organization_id)
    return OrganizationResponse.from_orm(org)


@router.put("/me", response_model=OrganizationResponse)
async def update_my_organization(
    org_data: OrganizationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    """Update current user's organization"""
    if current_user.role not in ["owner", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    service = OrganizationService(db)
    org = await service.update_organization(current_user.organization_id, org_data)
    return OrganizationResponse.from_orm(org)


@router.get("/me/users", response_model=List[UserResponse])
async def get_organization_users(
    pagination: PaginationParams = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[UserResponse]:
    """Get users in current organization"""
    service = OrganizationService(db)
    users = await service.get_organization_users(
        current_user.organization_id,
        page=pagination.page,
        limit=pagination.limit
    )
    return [UserResponse.from_orm(user) for user in users]


@router.post("/me/users/{user_id}/role")
async def update_user_role(
    user_id: UUID,
    role: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Update user role in organization"""
    if current_user.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only organization owners can update roles"
        )
    
    service = OrganizationService(db)
    await service.update_user_role(current_user.organization_id, user_id, role)
    return {"message": "User role updated successfully"}


@router.delete("/me/users/{user_id}")
async def remove_user_from_organization(
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Remove user from organization"""
    if current_user.role not in ["owner", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove yourself"
        )
    
    service = OrganizationService(db)
    await service.remove_user_from_organization(current_user.organization_id, user_id)
    return {"message": "User removed successfully"}