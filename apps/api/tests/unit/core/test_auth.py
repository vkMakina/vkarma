"""
Unit tests for authentication functionality
"""
import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    create_access_token,
    verify_token,
    get_password_hash,
    verify_password,
    get_current_user
)
from app.models import User


@pytest.mark.unit
@pytest.mark.auth
class TestAuthCore:
    """Test authentication core functions"""
    
    def test_create_access_token(self):
        """Test JWT token creation"""
        data = {"sub": "test@example.com"}
        token = create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_password_hashing(self):
        """Test password hashing and verification"""
        password = "testpassword123"
        hashed = get_password_hash(password)
        
        assert hashed != password
        assert verify_password(password, hashed) is True
        assert verify_password("wrongpassword", hashed) is False
    
    @pytest.mark.asyncio
    async def test_verify_valid_token(self):
        """Test token verification with valid token"""
        data = {"sub": "test@example.com"}
        token = create_access_token(data)
        
        payload = await verify_token(token)
        assert payload["sub"] == "test@example.com"
    
    @pytest.mark.asyncio
    async def test_verify_invalid_token(self):
        """Test token verification with invalid token"""
        invalid_token = "invalid.token.here"
        
        with pytest.raises(HTTPException) as exc_info:
            await verify_token(invalid_token)
        
        assert exc_info.value.status_code == 401


@pytest.mark.unit
@pytest.mark.auth
class TestGetCurrentUser:
    """Test get_current_user dependency"""
    
    @pytest.mark.asyncio
    async def test_get_current_user_success(self, test_user: User, db_session: AsyncSession):
        """Test successful user retrieval"""
        token = create_access_token({"sub": test_user.email})
        
        with patch("app.core.auth.get_db") as mock_get_db:
            mock_get_db.return_value = db_session
            
            user = await get_current_user(token, db_session)
            assert user.email == test_user.email
            assert user.id == test_user.id
    
    @pytest.mark.asyncio
    async def test_get_current_user_invalid_token(self, db_session: AsyncSession):
        """Test user retrieval with invalid token"""
        invalid_token = "invalid.token.here"
        
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(invalid_token, db_session)
        
        assert exc_info.value.status_code == 401
    
    @pytest.mark.asyncio
    async def test_get_current_user_nonexistent_user(self, db_session: AsyncSession):
        """Test user retrieval for non-existent user"""
        token = create_access_token({"sub": "nonexistent@example.com"})
        
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(token, db_session)
        
        assert exc_info.value.status_code == 401