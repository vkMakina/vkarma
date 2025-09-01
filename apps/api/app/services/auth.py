"""
Authentication service for SSO and token management
"""
import httpx
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, ExternalServiceError
from app.models import User
from app.services.user import UserService

settings = get_settings()


class AuthService:
    """Service for authentication operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_service = UserService(db)

    async def authenticate_google_user(self, token: str) -> User:
        """Authenticate user with Google token"""
        try:
            # Verify Google token
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"https://www.googleapis.com/oauth2/v1/userinfo?access_token={token}"
                )
                
                if response.status_code != 200:
                    raise AuthenticationError("Invalid Google token")
                
                user_info = response.json()
                
                if "error" in user_info:
                    raise AuthenticationError("Invalid Google token")

            # Extract user information
            google_id = user_info.get("id")
            email = user_info.get("email")
            name = user_info.get("name", email)
            
            if not google_id or not email:
                raise AuthenticationError("Incomplete Google user information")

            # Find existing user or create new one
            user = await self.user_service.get_user_by_google_id(google_id)
            
            if not user:
                user = await self.user_service.get_user_by_email(email)
                
                if user:
                    # Link Google account to existing user
                    user.google_id = google_id
                    await self.db.commit()
                else:
                    # Create new user
                    user = await self.user_service.create_sso_user(
                        email=email,
                        name=name,
                        provider="google",
                        provider_id=google_id
                    )

            return user
            
        except httpx.RequestError as e:
            raise ExternalServiceError("Google", f"Network error: {str(e)}")
        except Exception as e:
            if isinstance(e, (AuthenticationError, ExternalServiceError)):
                raise
            raise AuthenticationError(f"Google authentication failed: {str(e)}")

    async def authenticate_microsoft_user(self, token: str) -> User:
        """Authenticate user with Microsoft token"""
        try:
            # Verify Microsoft token
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://graph.microsoft.com/v1.0/me",
                    headers={"Authorization": f"Bearer {token}"}
                )
                
                if response.status_code != 200:
                    raise AuthenticationError("Invalid Microsoft token")
                
                user_info = response.json()
                
                if "error" in user_info:
                    raise AuthenticationError("Invalid Microsoft token")

            # Extract user information
            microsoft_id = user_info.get("id")
            email = user_info.get("mail") or user_info.get("userPrincipalName")
            name = user_info.get("displayName", email)
            
            if not microsoft_id or not email:
                raise AuthenticationError("Incomplete Microsoft user information")

            # Find existing user or create new one
            user = await self.user_service.get_user_by_microsoft_id(microsoft_id)
            
            if not user:
                user = await self.user_service.get_user_by_email(email)
                
                if user:
                    # Link Microsoft account to existing user
                    user.microsoft_id = microsoft_id
                    await self.db.commit()
                else:
                    # Create new user
                    user = await self.user_service.create_sso_user(
                        email=email,
                        name=name,
                        provider="microsoft",
                        provider_id=microsoft_id
                    )

            return user
            
        except httpx.RequestError as e:
            raise ExternalServiceError("Microsoft", f"Network error: {str(e)}")
        except Exception as e:
            if isinstance(e, (AuthenticationError, ExternalServiceError)):
                raise
            raise AuthenticationError(f"Microsoft authentication failed: {str(e)}")

    async def revoke_user_sessions(self, user_id: str) -> bool:
        """Revoke all user sessions (placeholder - would need Redis for token blacklisting)"""
        # In a real implementation, you would:
        # 1. Add tokens to a blacklist in Redis
        # 2. Check blacklist in token verification
        # 3. Set expiration on blacklist entries
        
        # For now, just return True
        return True

    async def change_user_password(self, user_id: str, new_password: str) -> bool:
        """Change user password"""
        user = await self.user_service.get_user_by_id(user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        from app.core.auth import hash_password
        user.hashed_password = hash_password(new_password)
        
        await self.db.commit()
        return True