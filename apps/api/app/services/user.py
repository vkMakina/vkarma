"""
User service for database operations
"""
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import hash_password, verify_password
from app.core.exceptions import NotFoundError, ValidationError
from app.models import User, Organization
from app.schemas import UserCreate, UserUpdate


class UserService:
    """Service for user operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_id(self, user_id: str | UUID) -> Optional[User]:
        """Get user by ID"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.organization))
            .where(User.id == str(user_id))
        )
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.organization))
            .where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password"""
        user = await self.get_user_by_email(email)
        
        if not user:
            return None
        
        if not user.hashed_password:
            return None  # SSO user
        
        if not verify_password(password, user.hashed_password):
            return None
        
        return user

    async def create_user(self, user_data: UserCreate) -> User:
        """Create a new user"""
        # Check if user already exists
        existing_user = await self.get_user_by_email(user_data.email)
        if existing_user:
            raise ValidationError("User with this email already exists")

        # Create or get organization
        organization = None
        if user_data.organization_name:
            # Create new organization
            organization = Organization(
                name=user_data.organization_name,
                plan="free"
            )
            self.db.add(organization)
            await self.db.flush()  # Get the ID
        else:
            # Find or create default organization
            result = await self.db.execute(
                select(Organization).where(Organization.name == "Default")
            )
            organization = result.scalar_one_or_none()
            
            if not organization:
                organization = Organization(
                    name="Default",
                    plan="free"
                )
                self.db.add(organization)
                await self.db.flush()

        # Create user
        user = User(
            email=user_data.email,
            name=user_data.name,
            hashed_password=hash_password(user_data.password),
            organization_id=organization.id,
            role="owner" if user_data.organization_name else "member",
            preferences={}
        )
        
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        
        return user

    async def update_user(self, user_id: str | UUID, user_data: UserUpdate) -> User:
        """Update user"""
        user = await self.get_user_by_id(user_id)
        if not user:
            raise NotFoundError("User")

        # Update fields
        if user_data.name is not None:
            user.name = user_data.name
        if user_data.avatar is not None:
            user.avatar = user_data.avatar
        if user_data.preferences is not None:
            user.preferences = user_data.preferences

        await self.db.commit()
        await self.db.refresh(user)
        
        return user

    async def delete_user(self, user_id: str | UUID) -> bool:
        """Delete user"""
        user = await self.get_user_by_id(user_id)
        if not user:
            raise NotFoundError("User")

        await self.db.delete(user)
        await self.db.commit()
        
        return True

    async def get_user_by_google_id(self, google_id: str) -> Optional[User]:
        """Get user by Google ID"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.organization))
            .where(User.google_id == google_id)
        )
        return result.scalar_one_or_none()

    async def get_user_by_microsoft_id(self, microsoft_id: str) -> Optional[User]:
        """Get user by Microsoft ID"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.organization))
            .where(User.microsoft_id == microsoft_id)
        )
        return result.scalar_one_or_none()

    async def create_sso_user(
        self, 
        email: str, 
        name: str, 
        provider: str, 
        provider_id: str,
        organization_name: Optional[str] = None
    ) -> User:
        """Create SSO user"""
        # Check if user already exists
        existing_user = await self.get_user_by_email(email)
        if existing_user:
            # Update SSO ID if not set
            if provider == "google" and not existing_user.google_id:
                existing_user.google_id = provider_id
            elif provider == "microsoft" and not existing_user.microsoft_id:
                existing_user.microsoft_id = provider_id
            
            await self.db.commit()
            return existing_user

        # Create or get organization
        organization = None
        if organization_name:
            organization = Organization(
                name=organization_name,
                plan="free"
            )
            self.db.add(organization)
            await self.db.flush()
        else:
            result = await self.db.execute(
                select(Organization).where(Organization.name == "Default")
            )
            organization = result.scalar_one_or_none()
            
            if not organization:
                organization = Organization(
                    name="Default",
                    plan="free"
                )
                self.db.add(organization)
                await self.db.flush()

        # Create user
        user_data = {
            "email": email,
            "name": name,
            "organization_id": organization.id,
            "role": "owner" if organization_name else "member",
            "preferences": {}
        }
        
        if provider == "google":
            user_data["google_id"] = provider_id
        elif provider == "microsoft":
            user_data["microsoft_id"] = provider_id

        user = User(**user_data)
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        
        return user