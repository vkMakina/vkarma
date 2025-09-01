"""
Integration tests for usage tracking API endpoints
"""
import pytest
from httpx import AsyncClient
from unittest.mock import patch

from app.services.usage_tracking import UsageType


@pytest.mark.integration
@pytest.mark.billing
class TestUsageAPI:
    """Test usage tracking API endpoints"""
    
    @pytest.mark.asyncio
    async def test_get_usage_summary_authenticated(
        self, client: AsyncClient, auth_headers: dict, mock_redis
    ):
        """Test getting usage summary when authenticated"""
        with patch("app.services.usage_tracking.UsageTrackingService.get_organization_usage_summary") as mock_summary:
            mock_summary.return_value = {
                "organization_id": "test-org-id",
                "plan": "free",
                "usage": {
                    "slides_created": {
                        "current": 45,
                        "limit": 100,
                        "percentage": 45.0,
                        "unlimited": False
                    }
                },
                "generated_at": "2023-01-01T00:00:00Z"
            }
            
            response = await client.get(
                "/api/usage/summary",
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["plan"] == "free"
            assert "usage" in data
    
    @pytest.mark.asyncio
    async def test_get_usage_summary_unauthenticated(self, client: AsyncClient):
        """Test getting usage summary when not authenticated"""
        response = await client.get("/api/usage/summary")
        
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_check_quota_within_limit(
        self, client: AsyncClient, auth_headers: dict, mock_redis
    ):
        """Test quota check when within limits"""
        with patch("app.services.usage_tracking.UsageTrackingService.check_quota") as mock_quota:
            mock_quota.return_value = {
                "allowed": True,
                "current_usage": 50,
                "limit": 100,
                "remaining": 50
            }
            
            response = await client.get(
                f"/api/usage/quota/{UsageType.SLIDES_CREATED.value}?amount=10",
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["allowed"] is True
            assert data["current_usage"] == 50
    
    @pytest.mark.asyncio
    async def test_check_quota_exceeds_limit(
        self, client: AsyncClient, auth_headers: dict, mock_redis
    ):
        """Test quota check when exceeding limits"""
        with patch("app.services.usage_tracking.UsageTrackingService.check_quota") as mock_quota:
            mock_quota.return_value = {
                "allowed": False,
                "current_usage": 95,
                "limit": 100,
                "remaining": 5
            }
            
            response = await client.get(
                f"/api/usage/quota/{UsageType.SLIDES_CREATED.value}?amount=20",
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["allowed"] is False
            assert data["current_usage"] == 95
    
    @pytest.mark.asyncio
    async def test_track_usage_manual(
        self, client: AsyncClient, auth_headers: dict, mock_redis
    ):
        """Test manual usage tracking"""
        with patch("app.services.usage_tracking.UsageTrackingService.track_usage") as mock_track:
            mock_track.return_value = {
                "success": True,
                "current_usage": 46,
                "usage_type": UsageType.SLIDES_CREATED.value
            }
            
            response = await client.post(
                f"/api/usage/track?usage_type={UsageType.SLIDES_CREATED.value}&amount=1",
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["current_usage"] == 46
    
    @pytest.mark.asyncio
    async def test_get_plan_limits(
        self, client: AsyncClient, auth_headers: dict, test_organization
    ):
        """Test getting plan limits"""
        response = await client.get(
            "/api/usage/limits",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["plan"] == "free"
        assert "limits" in data
    
    @pytest.mark.asyncio
    async def test_get_usage_analytics(
        self, client: AsyncClient, auth_headers: dict, mock_redis
    ):
        """Test getting usage analytics"""
        with patch("app.services.usage_tracking.UsageTrackingService.get_organization_usage_summary") as mock_summary:
            mock_summary.return_value = {
                "organization_id": "test-org-id",
                "plan": "free",
                "usage": {
                    "slides_created": {
                        "current": 85,
                        "limit": 100,
                        "percentage": 85.0,
                        "unlimited": False
                    }
                },
                "generated_at": "2023-01-01T00:00:00Z"
            }
            
            response = await client.get(
                "/api/usage/analytics",
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "analytics" in data
            assert "near_limits" in data["analytics"]