"""
Quota enforcement middleware
"""
import logging
from typing import Callable, Optional
from fastapi import Request, Response, HTTPException
from fastapi.security.utils import get_authorization_scheme_param
from starlette.middleware.base import BaseHTTPMiddleware

from app.services.usage_tracking import UsageTrackingService, UsageType, QuotaLimitExceeded
from app.services.auth import AuthService
from app.core.database import get_db_session

logger = logging.getLogger(__name__)


class QuotaEnforcementMiddleware(BaseHTTPMiddleware):
    """Middleware to enforce usage quotas before processing requests"""
    
    def __init__(self, app, quota_rules: Optional[dict] = None):
        super().__init__(app)
        
        # Define quota rules for different endpoints
        self.quota_rules = quota_rules or {
            # AI Generation endpoints
            "/api/ai/generate-outline": {
                "usage_type": UsageType.AI_REQUESTS,
                "amount": 1
            },
            "/api/ai/generate-slides": {
                "usage_type": UsageType.AI_REQUESTS,
                "amount": 1
            },
            "/api/ai/rewrite-slide": {
                "usage_type": UsageType.AI_REQUESTS,
                "amount": 1
            },
            
            # Export endpoints
            "/api/exports/.*/export": {
                "usage_type": UsageType.EXPORTS_GENERATED,
                "amount": 1,
                "regex": True
            },
            
            # Storage endpoints
            "/api/files/upload": {
                "usage_type": UsageType.STORAGE_USED,
                "amount": 0,  # Will be calculated based on file size
                "check_file_size": True
            },
            
            # Template creation
            "/api/templates": {
                "usage_type": UsageType.TEMPLATES_CREATED,
                "amount": 1,
                "methods": ["POST"]
            },
            
            # Dynamic bindings
            "/api/bindings": {
                "usage_type": UsageType.DYNAMIC_ELEMENTS,
                "amount": 1,
                "methods": ["POST"]
            }
        }
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and enforce quotas"""
        try:
            # Check if this endpoint requires quota enforcement
            quota_rule = self._get_quota_rule(request)
            
            if quota_rule:
                # Extract organization ID from request
                organization_id = await self._get_organization_id(request)
                
                if organization_id:
                    # Enforce quota
                    await self._enforce_quota(request, organization_id, quota_rule)
            
            # Process the request
            response = await call_next(request)
            
            # Track usage after successful request
            if quota_rule and response.status_code < 400:
                organization_id = await self._get_organization_id(request)
                if organization_id:
                    await self._track_usage(request, organization_id, quota_rule, response)
            
            return response
            
        except QuotaLimitExceeded as e:
            logger.warning(f"Quota exceeded: {e.message}")
            raise HTTPException(
                status_code=e.status_code,
                detail={
                    "error": e.error_code,
                    "message": e.message,
                    "details": e.details
                }
            )
        except Exception as e:
            logger.error(f"Quota middleware error: {e}", exc_info=True)
            # Don't block requests due to quota middleware errors
            return await call_next(request)
    
    def _get_quota_rule(self, request: Request) -> Optional[dict]:
        """Get quota rule for the current request"""
        path = request.url.path
        method = request.method
        
        for rule_path, rule in self.quota_rules.items():
            # Check if method matches (if specified)
            if "methods" in rule and method not in rule["methods"]:
                continue
            
            # Check path match
            if rule.get("regex", False):
                import re
                if re.match(rule_path, path):
                    return rule
            else:
                if path == rule_path:
                    return rule
        
        return None
    
    async def _get_organization_id(self, request: Request) -> Optional[str]:
        """Extract organization ID from authenticated user"""
        try:
            # Get authorization header
            authorization = request.headers.get("Authorization")
            if not authorization:
                return None
            
            scheme, token = get_authorization_scheme_param(authorization)
            if scheme.lower() != "bearer":
                return None
            
            # Verify token and get user
            auth_service = AuthService()
            user = await auth_service.verify_token(token)
            
            if user:
                return str(user.organization_id)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get organization ID: {e}")
            return None
    
    async def _enforce_quota(
        self, 
        request: Request, 
        organization_id: str, 
        quota_rule: dict
    ) -> None:
        """Enforce quota for the request"""
        try:
            async with get_db_session() as db:
                usage_service = UsageTrackingService(db)
                
                usage_type = quota_rule["usage_type"]
                amount = quota_rule.get("amount", 1)
                
                # Special handling for file uploads
                if quota_rule.get("check_file_size", False):
                    # For file uploads, we'll check this after getting file size
                    # For now, just check if they can upload at all
                    await usage_service.enforce_quota(
                        organization_id, 
                        UsageType.STORAGE_USED, 
                        0  # Will be checked again with actual file size
                    )
                else:
                    # Standard quota check
                    await usage_service.enforce_quota(
                        organization_id, 
                        usage_type, 
                        amount
                    )
                    
        except QuotaLimitExceeded:
            raise
        except Exception as e:
            logger.error(f"Quota enforcement failed: {e}", exc_info=True)
            # Don't block requests due to enforcement errors
    
    async def _track_usage(
        self, 
        request: Request, 
        organization_id: str, 
        quota_rule: dict,
        response: Response
    ) -> None:
        """Track usage after successful request"""
        try:
            async with get_db_session() as db:
                usage_service = UsageTrackingService(db)
                
                usage_type = quota_rule["usage_type"]
                amount = quota_rule.get("amount", 1)
                
                # Special handling for different usage types
                if quota_rule.get("check_file_size", False):
                    # For file uploads, get actual file size from response
                    content_length = response.headers.get("content-length")
                    if content_length:
                        amount = int(content_length)
                
                # Track the usage
                await usage_service.track_usage(
                    organization_id,
                    usage_type,
                    amount,
                    metadata={
                        "endpoint": request.url.path,
                        "method": request.method,
                        "user_agent": request.headers.get("user-agent", ""),
                        "timestamp": request.state.__dict__.get("start_time")
                    }
                )
                
        except Exception as e:
            logger.error(f"Usage tracking failed: {e}", exc_info=True)
            # Don't fail the request due to tracking errors


def create_quota_decorator(usage_type: UsageType, amount: int = 1):
    """Decorator to enforce quotas on specific functions"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Extract organization_id from kwargs or function context
            organization_id = kwargs.get('organization_id')
            
            if not organization_id:
                # Try to get from current user if available
                current_user = kwargs.get('current_user')
                if current_user:
                    organization_id = str(current_user.organization_id)
            
            if organization_id:
                async with get_db_session() as db:
                    usage_service = UsageTrackingService(db)
                    
                    # Enforce quota
                    await usage_service.enforce_quota(organization_id, usage_type, amount)
                    
                    # Execute the function
                    result = await func(*args, **kwargs)
                    
                    # Track usage after successful execution
                    await usage_service.track_usage(organization_id, usage_type, amount)
                    
                    return result
            else:
                # No organization context, execute without quota
                return await func(*args, **kwargs)
        
        return wrapper
    return decorator