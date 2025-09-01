"""
Integration tests for authentication API endpoints
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User, Organization


@pytest.mark.integration
@pytest.mark.auth
class TestAuthAPI:
    """Test authentication API endpoints"""
    
    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient, test_user: User):
        """Test successful login"""
        response = await client.post(
            "/api/auth/login",
            data={
                "username": test_user.email,
                "password": "testpass123"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client: AsyncClient, test_user: User):
        """Test login with invalid credentials"""
        response = await client.post(
            "/api/auth/login",
            data={
                "username": test_user.email,
                "password": "wrongpassword"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        assert response.status_code == 401
        data = response.json()
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_get_me_authenticated(self, client: AsyncClient, auth_headers: dict):
        """Test getting current user info when authenticated"""
        response = await client.get(
            "/api/auth/me",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "email" in data
        assert "name" in data
        assert data["email"] == "test@example.com"
    
    @pytest.mark.asyncio
    async def test_get_me_unauthenticated(self, client: AsyncClient):
        """Test getting current user info when not authenticated"""
        response = await client.get("/api/auth/me")
        
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_register_success(self, client: AsyncClient, db_session: AsyncSession):
        """Test successful user registration"""
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "newpassword123",
                "name": "New User",
                "organization_name": "New Organization"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["name"] == "New User"
        assert "organization" in data
    
    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, client: AsyncClient, test_user: User):
        """Test registration with duplicate email"""
        response = await client.post(
            "/api/auth/register",
            json={
                "email": test_user.email,
                "password": "password123",
                "name": "Duplicate User",
                "organization_name": "Duplicate Org"
            }
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "already registered" in data["message"].lower()


@pytest.mark.integration
@pytest.mark.auth
class TestOAuthAPI:
    """Test OAuth authentication endpoints"""
    
    @pytest.mark.asyncio
    async def test_google_oauth_redirect(self, client: AsyncClient):
        """Test Google OAuth redirect endpoint"""
        response = await client.get("/api/auth/google")
        
        # Should redirect to Google OAuth
        assert response.status_code == 307 or response.status_code == 302
    
    @pytest.mark.asyncio
    async def test_microsoft_oauth_redirect(self, client: AsyncClient):
        """Test Microsoft OAuth redirect endpoint"""
        response = await client.get("/api/auth/microsoft")
        
        # Should redirect to Microsoft OAuth
        assert response.status_code == 307 or response.status_code == 302