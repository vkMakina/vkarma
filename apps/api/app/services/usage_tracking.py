"""
Usage tracking and quota enforcement service
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, and_
from redis import Redis

from app.core.config import get_settings
from app.core.exceptions import VKarmaException
from app.models import Organization, User
from app.services.billing import BillingService

logger = logging.getLogger(__name__)
settings = get_settings()


class UsageType(str, Enum):
    """Types of usage that can be tracked"""
    SLIDES_CREATED = "slides_created"
    EXPORTS_GENERATED = "exports_generated"
    STORAGE_USED = "storage_used"
    AI_REQUESTS = "ai_requests"
    COLLABORATORS_INVITED = "collaborators_invited"
    TEMPLATES_CREATED = "templates_created"
    DYNAMIC_ELEMENTS = "dynamic_elements"


class QuotaLimitExceeded(VKarmaException):
    """Exception raised when quota limits are exceeded"""
    def __init__(self, usage_type: str, current: int, limit: int):
        super().__init__(
            f"Quota exceeded for {usage_type}: {current}/{limit}",
            400,
            "quota_exceeded",
            {
                "usage_type": usage_type,
                "current_usage": current,
                "limit": limit
            }
        )


class UsageTrackingService:
    """Service for tracking usage and enforcing quotas"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = Redis.from_url(settings.REDIS_URL) if settings.REDIS_URL else None
        
        # Plan limits configuration
        self.plan_limits = {
            "free": {
                UsageType.SLIDES_CREATED: 100,
                UsageType.EXPORTS_GENERATED: 20,
                UsageType.STORAGE_USED: 500 * 1024 * 1024,  # 500MB in bytes
                UsageType.AI_REQUESTS: 50,
                UsageType.COLLABORATORS_INVITED: 3,
                UsageType.TEMPLATES_CREATED: 5,
                UsageType.DYNAMIC_ELEMENTS: 2
            },
            "pro": {
                UsageType.SLIDES_CREATED: -1,  # unlimited
                UsageType.EXPORTS_GENERATED: -1,
                UsageType.STORAGE_USED: 50 * 1024 * 1024 * 1024,  # 50GB
                UsageType.AI_REQUESTS: 1000,
                UsageType.COLLABORATORS_INVITED: 25,
                UsageType.TEMPLATES_CREATED: -1,
                UsageType.DYNAMIC_ELEMENTS: -1
            },
            "enterprise": {
                UsageType.SLIDES_CREATED: -1,
                UsageType.EXPORTS_GENERATED: -1,
                UsageType.STORAGE_USED: -1,
                UsageType.AI_REQUESTS: -1,
                UsageType.COLLABORATORS_INVITED: -1,
                UsageType.TEMPLATES_CREATED: -1,
                UsageType.DYNAMIC_ELEMENTS: -1
            }
        }
    
    async def track_usage(
        self, 
        organization_id: str, 
        usage_type: UsageType, 
        amount: int = 1,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Track usage for an organization"""
        try:
            # Get current usage
            current_usage = await self.get_current_usage(organization_id, usage_type)
            new_usage = current_usage + amount
            
            # Store in Redis for real-time tracking
            if self.redis:
                cache_key = f"usage:{organization_id}:{usage_type.value}"
                period_key = f"usage:{organization_id}:{usage_type.value}:{self._get_period_key()}"
                
                # Update current period usage
                self.redis.set(cache_key, new_usage, ex=3600)  # Cache for 1 hour
                self.redis.incrby(period_key, amount)
                self.redis.expire(period_key, 86400 * 32)  # Keep for ~1 month
            
            # Log usage event
            await self._log_usage_event(organization_id, usage_type, amount, metadata)
            
            return {
                "organization_id": organization_id,
                "usage_type": usage_type.value,
                "current_usage": new_usage,
                "amount_added": amount
            }
            
        except Exception as e:
            logger.error(f"Usage tracking failed: {e}", exc_info=True)
            raise VKarmaException(f"Usage tracking failed: {str(e)}", 500)
    
    async def check_quota(
        self, 
        organization_id: str, 
        usage_type: UsageType,
        amount: int = 1
    ) -> Dict[str, Any]:
        """Check if usage would exceed quota limits"""
        try:
            # Get organization plan
            result = await self.db.execute(
                select(Organization.plan).where(Organization.id == organization_id)
            )
            plan = result.scalar_one_or_none()
            
            if not plan:
                raise VKarmaException("Organization not found", 404)
            
            # Get plan limits
            limits = self.plan_limits.get(plan, {})
            limit = limits.get(usage_type, -1)
            
            # If unlimited (-1), always allow
            if limit == -1:
                return {
                    "allowed": True,
                    "current_usage": 0,
                    "limit": -1,
                    "remaining": -1
                }
            
            # Get current usage
            current_usage = await self.get_current_usage(organization_id, usage_type)
            projected_usage = current_usage + amount
            
            allowed = projected_usage <= limit
            remaining = max(0, limit - current_usage)
            
            return {
                "allowed": allowed,
                "current_usage": current_usage,
                "limit": limit,
                "remaining": remaining,
                "would_exceed": projected_usage > limit
            }
            
        except Exception as e:
            logger.error(f"Quota check failed: {e}", exc_info=True)
            raise VKarmaException(f"Quota check failed: {str(e)}", 500)
    
    async def enforce_quota(
        self, 
        organization_id: str, 
        usage_type: UsageType,
        amount: int = 1
    ) -> None:
        """Enforce quota limits, raise exception if exceeded"""
        quota_check = await self.check_quota(organization_id, usage_type, amount)
        
        if not quota_check["allowed"]:
            raise QuotaLimitExceeded(
                usage_type.value,
                quota_check["current_usage"],
                quota_check["limit"]
            )
    
    async def get_current_usage(
        self, 
        organization_id: str, 
        usage_type: UsageType
    ) -> int:
        """Get current usage for an organization and usage type"""
        try:
            # Try Redis cache first
            if self.redis:
                cache_key = f"usage:{organization_id}:{usage_type.value}"
                cached_usage = self.redis.get(cache_key)
                if cached_usage is not None:
                    return int(cached_usage)
            
            # Calculate usage based on usage type
            if usage_type == UsageType.SLIDES_CREATED:
                return await self._get_slides_created_count(organization_id)
            elif usage_type == UsageType.EXPORTS_GENERATED:
                return await self._get_exports_count(organization_id)
            elif usage_type == UsageType.STORAGE_USED:
                return await self._get_storage_usage(organization_id)
            elif usage_type == UsageType.AI_REQUESTS:
                return await self._get_ai_requests_count(organization_id)
            elif usage_type == UsageType.COLLABORATORS_INVITED:
                return await self._get_collaborators_count(organization_id)
            elif usage_type == UsageType.TEMPLATES_CREATED:
                return await self._get_templates_count(organization_id)
            elif usage_type == UsageType.DYNAMIC_ELEMENTS:
                return await self._get_dynamic_elements_count(organization_id)
            else:
                return 0
                
        except Exception as e:
            logger.error(f"Usage calculation failed: {e}", exc_info=True)
            return 0
    
    async def get_organization_usage_summary(
        self, 
        organization_id: str
    ) -> Dict[str, Any]:
        """Get comprehensive usage summary for an organization"""
        try:
            # Get organization plan
            result = await self.db.execute(
                select(Organization.plan).where(Organization.id == organization_id)
            )
            plan = result.scalar_one_or_none()
            
            if not plan:
                raise VKarmaException("Organization not found", 404)
            
            # Get limits for the plan
            limits = self.plan_limits.get(plan, {})
            
            # Calculate usage for each type
            usage_summary = {}
            for usage_type in UsageType:
                current_usage = await self.get_current_usage(organization_id, usage_type)
                limit = limits.get(usage_type, -1)
                
                usage_summary[usage_type.value] = {
                    "current": current_usage,
                    "limit": limit,
                    "unlimited": limit == -1,
                    "percentage": (current_usage / limit * 100) if limit > 0 else 0,
                    "remaining": max(0, limit - current_usage) if limit > 0 else -1
                }
            
            return {
                "organization_id": organization_id,
                "plan": plan,
                "usage": usage_summary,
                "generated_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Usage summary generation failed: {e}", exc_info=True)
            raise VKarmaException(f"Usage summary failed: {str(e)}", 500)
    
    async def reset_monthly_usage(self, organization_id: str) -> None:
        """Reset monthly usage counters (called by scheduled job)"""
        try:
            if self.redis:
                # Clear Redis cache for monthly usage types
                monthly_types = [
                    UsageType.SLIDES_CREATED,
                    UsageType.EXPORTS_GENERATED,
                    UsageType.AI_REQUESTS
                ]
                
                for usage_type in monthly_types:
                    cache_key = f"usage:{organization_id}:{usage_type.value}"
                    self.redis.delete(cache_key)
            
            logger.info(f"Reset monthly usage for organization {organization_id}")
            
        except Exception as e:
            logger.error(f"Usage reset failed: {e}", exc_info=True)
    
    # Helper methods for calculating specific usage types
    async def _get_slides_created_count(self, organization_id: str) -> int:
        """Get count of slides created this month"""
        # This would query the actual slide creation records
        # For now, return a placeholder
        return 0
    
    async def _get_exports_count(self, organization_id: str) -> int:
        """Get count of exports generated this month"""
        # Query export records from current month
        return 0
    
    async def _get_storage_usage(self, organization_id: str) -> int:
        """Get total storage used in bytes"""
        # Query file storage usage
        return 0
    
    async def _get_ai_requests_count(self, organization_id: str) -> int:
        """Get count of AI requests this month"""
        # Query AI usage records
        return 0
    
    async def _get_collaborators_count(self, organization_id: str) -> int:
        """Get count of active collaborators"""
        # Query user count for organization
        result = await self.db.execute(
            select(func.count(User.id)).where(User.organization_id == organization_id)
        )
        return result.scalar() or 0
    
    async def _get_templates_count(self, organization_id: str) -> int:
        """Get count of custom templates created"""
        return 0
    
    async def _get_dynamic_elements_count(self, organization_id: str) -> int:
        """Get count of dynamic elements configured"""
        return 0
    
    async def _log_usage_event(
        self, 
        organization_id: str, 
        usage_type: UsageType, 
        amount: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log usage event for analytics and billing"""
        try:
            # This would store detailed usage events in a separate table
            # For Stripe metered billing, you might also report usage here
            logger.info(
                f"Usage event: org={organization_id}, type={usage_type.value}, amount={amount}"
            )
            
        except Exception as e:
            logger.error(f"Usage event logging failed: {e}", exc_info=True)
    
    def _get_period_key(self) -> str:
        """Get current billing period key (YYYY-MM)"""
        return datetime.utcnow().strftime("%Y-%m")