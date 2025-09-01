"""
End-to-end tests for core user workflows
"""
import pytest
from httpx import AsyncClient
from unittest.mock import patch


@pytest.mark.e2e
@pytest.mark.slow
class TestUserWorkflow:
    """Test complete user workflows end-to-end"""
    
    @pytest.mark.asyncio
    async def test_complete_presentation_workflow(self, client: AsyncClient):
        """Test complete workflow: register -> login -> create deck -> generate slides -> export"""
        
        # Step 1: Register new user
        register_response = await client.post(
            "/api/auth/register",
            json={
                "email": "e2e@example.com",
                "password": "e2epassword123",
                "name": "E2E Test User",
                "organization_name": "E2E Test Organization"
            }
        )
        assert register_response.status_code == 201
        
        # Step 2: Login
        login_response = await client.post(
            "/api/auth/login",
            data={
                "username": "e2e@example.com",
                "password": "e2epassword123"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert login_response.status_code == 200
        
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 3: Create a new deck
        with patch("app.services.ai_service.AIService.generate_outline") as mock_outline:
            mock_outline.return_value = {
                "title": "AI in Healthcare",
                "outline": [
                    {"title": "Introduction", "content": "Overview of AI applications"},
                    {"title": "Current Applications", "content": "Existing AI solutions"},
                    {"title": "Future Prospects", "content": "Emerging opportunities"}
                ]
            }
            
            deck_response = await client.post(
                "/api/decks",
                json={
                    "title": "AI in Healthcare",
                    "description": "A presentation about AI applications in healthcare"
                },
                headers=headers
            )
            assert deck_response.status_code == 201
            
            deck_id = deck_response.json()["id"]
        
        # Step 4: Generate AI outline
        with patch("app.services.ai_service.AIService.generate_outline") as mock_outline:
            mock_outline.return_value = {
                "title": "AI in Healthcare",
                "outline": [
                    {"title": "Introduction", "content": "Overview of AI applications"},
                    {"title": "Current Applications", "content": "Existing AI solutions"},
                    {"title": "Future Prospects", "content": "Emerging opportunities"}
                ]
            }
            
            outline_response = await client.post(
                f"/api/ai/generate-outline",
                json={
                    "topic": "AI in Healthcare",
                    "deck_id": deck_id
                },
                headers=headers
            )
            assert outline_response.status_code == 200
        
        # Step 5: Generate slides from outline
        with patch("app.services.ai_service.AIService.generate_slide_content") as mock_slides:
            mock_slides.return_value = {
                "slides": [
                    {
                        "title": "Introduction",
                        "content": "AI is transforming healthcare...",
                        "layout": "title_content"
                    },
                    {
                        "title": "Current Applications",
                        "content": "Diagnostic imaging, drug discovery...",
                        "layout": "title_content"
                    }
                ]
            }
            
            slides_response = await client.post(
                f"/api/ai/generate-slides",
                json={
                    "deck_id": deck_id,
                    "outline": outline_response.json()["outline"]
                },
                headers=headers
            )
            assert slides_response.status_code == 200
        
        # Step 6: Export to PPTX
        with patch("app.services.export_service.ExportService.export_to_pptx") as mock_export:
            mock_export.return_value = {
                "file_url": "https://storage.example.com/exports/deck.pptx",
                "file_size": 1024000
            }
            
            export_response = await client.post(
                f"/api/exports/pptx",
                json={"deck_id": deck_id},
                headers=headers
            )
            assert export_response.status_code == 200
            export_data = export_response.json()
            assert "file_url" in export_data
        
        # Step 7: Check usage tracking
        usage_response = await client.get(
            "/api/usage/summary",
            headers=headers
        )
        assert usage_response.status_code == 200
        usage_data = usage_response.json()
        assert usage_data["usage"]["slides_created"]["current"] > 0
        assert usage_data["usage"]["exports_generated"]["current"] > 0
    
    @pytest.mark.asyncio
    async def test_quota_enforcement_workflow(self, client: AsyncClient):
        """Test quota enforcement in realistic workflow"""
        
        # Register user with free plan
        register_response = await client.post(
            "/api/auth/register",
            json={
                "email": "quota@example.com",
                "password": "quotatest123",
                "name": "Quota Test User",
                "organization_name": "Quota Test Org"
            }
        )
        assert register_response.status_code == 201
        
        # Login
        login_response = await client.post(
            "/api/auth/login",
            data={
                "username": "quota@example.com",
                "password": "quotatest123"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Mock usage tracking to simulate near-limit usage
        with patch("app.services.usage_tracking.UsageTrackingService.check_quota") as mock_quota:
            # First request: within limit
            mock_quota.return_value = {
                "allowed": True,
                "current_usage": 95,
                "limit": 100,
                "remaining": 5
            }
            
            quota_response = await client.get(
                "/api/usage/quota/slides_created?amount=3",
                headers=headers
            )
            assert quota_response.status_code == 200
            assert quota_response.json()["allowed"] is True
            
            # Second request: exceeds limit
            mock_quota.return_value = {
                "allowed": False,
                "current_usage": 95,
                "limit": 100,
                "remaining": 5
            }
            
            quota_response = await client.get(
                "/api/usage/quota/slides_created?amount=10",
                headers=headers
            )
            assert quota_response.status_code == 200
            assert quota_response.json()["allowed"] is False