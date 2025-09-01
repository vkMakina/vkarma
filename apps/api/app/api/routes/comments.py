"""
Comments routes
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas import (
    CommentCreate, CommentUpdate, CommentResponse,
    PaginationParams, PaginatedResponse
)

router = APIRouter()


@router.get("/", response_model=PaginatedResponse)
async def get_comments(
    deck_id: UUID,
    slide_id: str = None,
    pagination: PaginationParams = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get comments for deck/slide"""
    # Placeholder implementation
    return PaginatedResponse(
        items=[],
        total=0,
        page=pagination.page,
        limit=pagination.limit,
        pages=0
    )


@router.post("/", response_model=CommentResponse)
async def create_comment(
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new comment"""
    # Placeholder implementation
    pass


@router.put("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: UUID,
    comment_data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update comment"""
    # Placeholder implementation
    pass


@router.delete("/{comment_id}")
async def delete_comment(
    comment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete comment"""
    # Placeholder implementation
    pass


@router.post("/{comment_id}/resolve")
async def resolve_comment(
    comment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark comment as resolved"""
    # Placeholder implementation
    pass