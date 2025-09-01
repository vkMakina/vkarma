"""
Unit tests for usage tracking service
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.usage_tracking import UsageTrackingService, UsageType
from app.core.exceptions import QuotaExceededException


@pytest.mark.unit
@pytest.mark.billing
class TestUsageTrackingService:
    """Test usage tracking service functionality"""
    
    @pytest.fixture
    def usage_service(self, db_session: AsyncSession):
        """Create usage tracking service instance"""
        return UsageTrackingService(db_session)
    
    @pytest.fixture
    def mock_redis(self, mocker):
        """Mock Redis instance"""
        return mocker.patch("app.services.usage_tracking.Redis.from_url")
    
    @pytest.mark.asyncio
    async def test_track_usage_success(self, usage_service, mock_redis):
        """Test successful usage tracking"""
        organization_id = "test-org-id"
        usage_type = UsageType.SLIDES_CREATED
        amount = 1
        
        # Mock Redis operations
        mock_redis_instance = MagicMock()
        mock_redis.return_value = mock_redis_instance
        mock_redis_instance.get.return_value = None
        mock_redis_instance.incrby.return_value = amount
        
        result = await usage_service.track_usage(
            organization_id, usage_type, amount
        )
        
        assert result["success"] is True
        assert result["current_usage"] == amount
        assert result["usage_type"] == usage_type.value
    
    @pytest.mark.asyncio
    async def test_check_quota_within_limit(self, usage_service, mock_redis):
        """Test quota check when within limits"""
        organization_id = "test-org-id"
        usage_type = UsageType.SLIDES_CREATED
        amount = 10
        current_usage = 50
        
        # Mock Redis and organization plan
        mock_redis_instance = MagicMock()
        mock_redis.return_value = mock_redis_instance
        mock_redis_instance.get.return_value = str(current_usage).encode()
        
        with patch.object(usage_service, 'get_organization_plan', return_value="free"):
            result = await usage_service.check_quota(
                organization_id, usage_type, amount
            )
        
        assert result["allowed"] is True
        assert result["current_usage"] == current_usage
        assert result["limit"] == 100  # Free plan limit
    
    @pytest.mark.asyncio
    async def test_check_quota_exceeds_limit(self, usage_service, mock_redis):
        """Test quota check when exceeding limits"""
        organization_id = "test-org-id"
        usage_type = UsageType.SLIDES_CREATED
        amount = 60
        current_usage = 95
        
        # Mock Redis and organization plan
        mock_redis_instance = MagicMock()
        mock_redis.return_value = mock_redis_instance
        mock_redis_instance.get.return_value = str(current_usage).encode()
        
        with patch.object(usage_service, 'get_organization_plan', return_value="free"):
            result = await usage_service.check_quota(
                organization_id, usage_type, amount
            )
        
        assert result["allowed"] is False
        assert result["current_usage"] == current_usage
        assert result["limit"] == 100
    
    @pytest.mark.asyncio
    async def test_enforce_quota_success(self, usage_service, mock_redis):
        """Test quota enforcement when within limits"""
        organization_id = "test-org-id"
        usage_type = UsageType.EXPORTS_GENERATED
        amount = 5
        current_usage = 10
        
        # Mock Redis and organization plan
        mock_redis_instance = MagicMock()
        mock_redis.return_value = mock_redis_instance
        mock_redis_instance.get.return_value = str(current_usage).encode()
        
        with patch.object(usage_service, 'get_organization_plan', return_value="free"):
            # Should not raise exception
            await usage_service.enforce_quota(
                organization_id, usage_type, amount
            )
    
    @pytest.mark.asyncio
    async def test_enforce_quota_exceeds_limit(self, usage_service, mock_redis):
        """Test quota enforcement when exceeding limits"""
        organization_id = "test-org-id"
        usage_type = UsageType.EXPORTS_GENERATED
        amount = 15
        current_usage = 18
        
        # Mock Redis and organization plan
        mock_redis_instance = MagicMock()
        mock_redis.return_value = mock_redis_instance
        mock_redis_instance.get.return_value = str(current_usage).encode()
        
        with patch.object(usage_service, 'get_organization_plan', return_value="free"):
            with pytest.raises(QuotaExceededException) as exc_info:
                await usage_service.enforce_quota(
                    organization_id, usage_type, amount
                )
            
            assert exc_info.value.status_code == 429
            assert "quota exceeded" in exc_info.value.message.lower()
    
    @pytest.mark.asyncio
    async def test_get_organization_usage_summary(self, usage_service, mock_redis):
        """Test usage summary generation"""
        organization_id = "test-org-id"
        
        # Mock Redis values for different usage types
        mock_redis_instance = MagicMock()
        mock_redis.return_value = mock_redis_instance
        
        def redis_get_side_effect(key):
            if "slides_created" in key:
                return b"45"
            elif "exports_generated" in key:
                return b"12"
            elif "storage_used" in key:
                return b"314572800"  # 300MB in bytes
            return b"0"
        
        mock_redis_instance.get.side_effect = redis_get_side_effect
        
        with patch.object(usage_service, 'get_organization_plan', return_value="free"):
            summary = await usage_service.get_organization_usage_summary(organization_id)
        
        assert summary["organization_id"] == organization_id
        assert summary["plan"] == "free"
        assert "usage" in summary
        assert "slides_created" in summary["usage"]
        assert summary["usage"]["slides_created"]["current"] == 45
        assert summary["usage"]["slides_created"]["limit"] == 100
        assert summary["usage"]["slides_created"]["percentage"] == 45.0