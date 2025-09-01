"""
Organization service for database operations
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, ValidationError, AuthorizationError
from app.models import Organization, User
from app.schemas import OrganizationCreate, OrganizationUpdate


class OrganizationService:
    """Service for organization operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_organization_by_id(self, org_id: str | UUID) -> Optional[Organization]:
        """Get organization by ID"""
        result = await self.db.execute(
            select(Organization).where(Organization.id == str(org_id))
        )
        return result.scalar_one_or_none()

    async def create_organization(self, org_data: OrganizationCreate, owner_id: UUID) -> Organization:
        """Create a new organization"""
        organization = Organization(
            name=org_data.name,
            plan=org_data.plan,
            settings={}
        )
        
        self.db.add(organization)
        await self.db.flush()
        
        # Update owner's organization
        result = await self.db.execute(
            select(User).where(User.id == owner_id)
        )
        owner = result.scalar_one_or_none()
        if owner:
            owner.organization_id = organization.id
            owner.role = "owner"
        
        await self.db.commit()
        await self.db.refresh(organization)
        
        return organization

    async def update_organization(self, org_id: str | UUID, org_data: OrganizationUpdate) -> Organization:
        """Update organization"""
        org = await self.get_organization_by_id(org_id)
        if not org:
            raise NotFoundError("Organization")

        # Update fields
        if org_data.name is not None:
            org.name = org_data.name
        if org_data.settings is not None:
            org.settings = org_data.settings

        await self.db.commit()
        await self.db.refresh(org)
        
        return org

    async def delete_organization(self, org_id: str | UUID) -> bool:
        """Delete organization"""
        org = await self.get_organization_by_id(org_id)
        if not org:
            raise NotFoundError("Organization")

        await self.db.delete(org)
        await self.db.commit()
        
        return True

    async def get_organization_users(
        self, 
        org_id: str | UUID, 
        page: int = 1, 
        limit: int = 20
    ) -> List[User]:
        """Get users in organization"""
        offset = (page - 1) * limit
        
        result = await self.db.execute(
            select(User)
            .where(User.organization_id == str(org_id))
            .offset(offset)
            .limit(limit)
            .order_by(User.created_at.desc())
        )
        return result.scalars().all()

    async def add_user_to_organization(self, org_id: str | UUID, user_id: str | UUID, role: str = "member") -> bool:
        """Add user to organization"""
        if role not in ["owner", "admin", "member"]:
            raise ValidationError("Invalid role")

        result = await self.db.execute(
            select(User).where(User.id == str(user_id))
        )
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundError("User")

        user.organization_id = org_id
        user.role = role
        
        await self.db.commit()
        return True

    async def remove_user_from_organization(self, org_id: str | UUID, user_id: str | UUID) -> bool:
        """Remove user from organization"""
        result = await self.db.execute(
            select(User).where(
                User.id == str(user_id),
                User.organization_id == str(org_id)
            )
        )
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundError("User")

        if user.role == "owner":
            raise ValidationError("Cannot remove organization owner")

        await self.db.delete(user)
        await self.db.commit()
        
        return True

    async def update_user_role(self, org_id: str | UUID, user_id: str | UUID, role: str) -> bool:
        """Update user role in organization"""
        if role not in ["owner", "admin", "member"]:
            raise ValidationError("Invalid role")

        result = await self.db.execute(
            select(User).where(
                User.id == str(user_id),
                User.organization_id == str(org_id)
            )
        )
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundError("User")

        user.role = role
        await self.db.commit()
        
        return True

    async def get_organization_stats(self, org_id: str | UUID) -> dict:
        """Get organization statistics"""
        # Count users
        user_result = await self.db.execute(
            select(User.id).where(User.organization_id == str(org_id))
        )
        user_count = len(user_result.scalars().all())

        # TODO: Add more stats (projects, decks, usage, etc.)
        
        return {
            "user_count": user_count,
            "project_count": 0,  # Placeholder
            "deck_count": 0,     # Placeholder
            "storage_used": 0,   # Placeholder
        }

    async def check_user_permission(self, user_id: str | UUID, org_id: str | UUID, required_role: str = "member") -> bool:
        """Check if user has required permission in organization"""
        result = await self.db.execute(
            select(User).where(
                User.id == str(user_id),
                User.organization_id == str(org_id)
            )
        )
        user = result.scalar_one_or_none()
        if not user:
            return False

        role_hierarchy = {"member": 1, "admin": 2, "owner": 3}
        user_level = role_hierarchy.get(user.role, 0)
        required_level = role_hierarchy.get(required_role, 1)
        
        return user_level >= required_level