"""
Usage tracking routes
"""
import logging
from typing import Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.services.usage_tracking import UsageTrackingService, UsageType

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/summary")
async def get_usage_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get usage summary for current organization"""
    try:
        usage_service = UsageTrackingService(db)
        summary = await usage_service.get_organization_usage_summary(
            str(current_user.organization_id)
        )
        return summary
        
    except Exception as e:
        logger.error(f"Usage summary failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Usage summary failed: {str(e)}")


@router.get("/quota/{usage_type}")
async def check_quota(
    usage_type: UsageType,
    amount: int = 1,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Check quota for specific usage type"""
    try:
        usage_service = UsageTrackingService(db)
        quota_check = await usage_service.check_quota(
            str(current_user.organization_id),
            usage_type,
            amount
        )
        return quota_check
        
    except Exception as e:
        logger.error(f"Quota check failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Quota check failed: {str(e)}")


@router.get("/current/{usage_type}")
async def get_current_usage(
    usage_type: UsageType,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current usage for specific type"""
    try:
        usage_service = UsageTrackingService(db)
        current_usage = await usage_service.get_current_usage(
            str(current_user.organization_id),
            usage_type
        )
        
        return {
            "usage_type": usage_type.value,
            "current_usage": current_usage
        }
        
    except Exception as e:
        logger.error(f"Usage retrieval failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Usage retrieval failed: {str(e)}")


@router.post("/track")
async def track_usage_manual(
    usage_type: UsageType,
    amount: int = 1,
    metadata: Dict[str, Any] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Manually track usage (for testing or special cases)"""
    try:
        usage_service = UsageTrackingService(db)
        result = await usage_service.track_usage(
            str(current_user.organization_id),
            usage_type,
            amount,
            metadata
        )
        return result
        
    except Exception as e:
        logger.error(f"Manual usage tracking failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Usage tracking failed: {str(e)}")


@router.get("/limits")
async def get_plan_limits(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get plan limits for current organization"""
    try:
        usage_service = UsageTrackingService(db)
        
        # Get organization plan
        from sqlalchemy import select
        from app.models import Organization
        
        result = await db.execute(
            select(Organization.plan).where(Organization.id == current_user.organization_id)
        )
        plan = result.scalar_one_or_none()
        
        if not plan:
            raise HTTPException(status_code=404, detail="Organization not found")
        
        limits = usage_service.plan_limits.get(plan, {})
        
        return {
            "plan": plan,
            "limits": {
                usage_type.value: limit for usage_type, limit in limits.items()
            }
        }
        
    except Exception as e:
        logger.error(f"Plan limits retrieval failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Plan limits retrieval failed: {str(e)}")


@router.get("/history/{usage_type}")
async def get_usage_history(
    usage_type: UsageType,
    months: int = 12,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get usage history for specific type"""
    try:
        # This would query historical usage data
        # For now, return placeholder data
        
        import calendar
        from datetime import datetime, timedelta
        
        history = []
        current_date = datetime.utcnow()
        
        for i in range(months):
            month_date = current_date - timedelta(days=30 * i)
            month_name = calendar.month_name[month_date.month]
            
            # This would be replaced with actual historical data
            history.append({
                "period": f"{month_name} {month_date.year}",
                "usage": 50 + (i * 10),  # Placeholder data
                "timestamp": month_date.isoformat()
            })
        
        return {
            "usage_type": usage_type.value,
            "history": list(reversed(history))
        }
        
    except Exception as e:
        logger.error(f"Usage history retrieval failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Usage history retrieval failed: {str(e)}")


@router.post("/reset-monthly")
async def reset_monthly_usage(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Reset monthly usage counters (admin only)"""
    try:
        # This should be restricted to admin users
        if current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        usage_service = UsageTrackingService(db)
        await usage_service.reset_monthly_usage(str(current_user.organization_id))
        
        return {"message": "Monthly usage reset successfully"}
        
    except Exception as e:
        logger.error(f"Usage reset failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Usage reset failed: {str(e)}")


@router.get("/analytics")
async def get_usage_analytics(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get usage analytics and insights"""
    try:
        usage_service = UsageTrackingService(db)
        summary = await usage_service.get_organization_usage_summary(
            str(current_user.organization_id)
        )
        
        # Calculate analytics
        analytics = {
            "total_usage_percentage": 0,
            "trending_up": [],
            "trending_down": [],
            "near_limits": [],
            "recommendations": []
        }
        
        for usage_type, data in summary["usage"].items():
            percentage = data["percentage"]
            
            # Check for near limits (>80%)
            if 0 < percentage > 80:
                analytics["near_limits"].append({
                    "type": usage_type,
                    "percentage": percentage,
                    "current": data["current"],
                    "limit": data["limit"]
                })
            
            # Add to total percentage (average)
            if not data["unlimited"]:
                analytics["total_usage_percentage"] += percentage
        
        # Calculate average usage percentage
        limited_types = [d for d in summary["usage"].values() if not d["unlimited"]]
        if limited_types:
            analytics["total_usage_percentage"] /= len(limited_types)
        
        # Generate recommendations
        if analytics["near_limits"]:
            analytics["recommendations"].append({
                "type": "upgrade_plan",
                "message": "Consider upgrading your plan to avoid hitting usage limits",
                "priority": "high"
            })
        
        return {
            "organization_id": summary["organization_id"],
            "plan": summary["plan"],
            "analytics": analytics,
            "generated_at": summary["generated_at"]
        }
        
    except Exception as e:
        logger.error(f"Usage analytics failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Usage analytics failed: {str(e)}")