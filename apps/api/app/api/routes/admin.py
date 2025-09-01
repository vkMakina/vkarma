"""
Admin panel API endpoints for VKarma
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy import text, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import get_current_user
from app.core.database import get_db
from app.core.observability import tracer
from app.models import User, Organization, Deck, Slide, Template, UsageRecord, Subscription
from app.services.billing_service import BillingService
from app.services.usage_tracking import UsageTrackingService

router = APIRouter()
logger = logging.getLogger(__name__)


def require_admin(current_user: User = Depends(get_current_user)):
    """Dependency to require admin access"""
    if current_user.role != "admin" and not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


@router.get("/dashboard")
async def admin_dashboard(
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get admin dashboard overview"""
    with tracer.start_as_current_span("admin_dashboard") as span:
        try:
            # System statistics
            stats = {}
            
            # User statistics
            total_users = await db.execute(text("SELECT COUNT(*) FROM users"))
            stats["total_users"] = total_users.scalar()
            
            active_users = await db.execute(
                text("SELECT COUNT(*) FROM users WHERE last_login >= :since"),
                {"since": datetime.utcnow() - timedelta(days=30)}
            )
            stats["active_users_30d"] = active_users.scalar()
            
            new_users = await db.execute(
                text("SELECT COUNT(*) FROM users WHERE created_at >= :since"),
                {"since": datetime.utcnow() - timedelta(days=7)}
            )
            stats["new_users_7d"] = new_users.scalar()
            
            # Organization statistics
            total_orgs = await db.execute(text("SELECT COUNT(*) FROM organizations"))
            stats["total_organizations"] = total_orgs.scalar()
            
            # Plan distribution
            plan_distribution = await db.execute(
                text("SELECT plan, COUNT(*) as count FROM organizations GROUP BY plan")
            )
            stats["plan_distribution"] = {row[0]: row[1] for row in plan_distribution}
            
            # Content statistics
            total_decks = await db.execute(text("SELECT COUNT(*) FROM decks"))
            stats["total_decks"] = total_decks.scalar()
            
            published_decks = await db.execute(
                text("SELECT COUNT(*) FROM decks WHERE status = 'published'")
            )
            stats["published_decks"] = published_decks.scalar()
            
            total_slides = await db.execute(text("SELECT COUNT(*) FROM slides"))
            stats["total_slides"] = total_slides.scalar()
            
            # Template statistics
            total_templates = await db.execute(text("SELECT COUNT(*) FROM templates"))
            stats["total_templates"] = total_templates.scalar()
            
            public_templates = await db.execute(
                text("SELECT COUNT(*) FROM templates WHERE is_public = true")
            )
            stats["public_templates"] = public_templates.scalar()
            
            # Usage statistics (last 24 hours)
            yesterday = datetime.utcnow() - timedelta(days=1)
            usage_24h = await db.execute(
                text("""
                    SELECT usage_type, SUM(amount) as total 
                    FROM usage_records 
                    WHERE created_at >= :since 
                    GROUP BY usage_type
                """),
                {"since": yesterday}
            )
            stats["usage_24h"] = {row[0]: row[1] for row in usage_24h}
            
            # Revenue statistics (if available)
            try:
                revenue_30d = await db.execute(
                    text("""
                        SELECT SUM(amount) 
                        FROM subscriptions s
                        JOIN organizations o ON s.organization_id = o.id 
                        WHERE s.status = 'active' 
                        AND s.current_period_start >= :since
                    """),
                    {"since": datetime.utcnow() - timedelta(days=30)}
                )
                stats["revenue_30d"] = revenue_30d.scalar() or 0
            except Exception as e:
                logger.warning(f"Could not fetch revenue data: {e}")
                stats["revenue_30d"] = 0
            
            span.set_attributes({
                "admin.total_users": stats["total_users"],
                "admin.total_organizations": stats["total_organizations"],
                "admin.total_decks": stats["total_decks"],
            })
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "statistics": stats,
                "admin_user": admin_user.email
            }
            
        except Exception as e:
            logger.error(f"Admin dashboard error: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to load dashboard")


@router.get("/organizations")
async def list_organizations(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    plan: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """List all organizations with filtering"""
    with tracer.start_as_current_span("admin_list_organizations") as span:
        try:
            query = "SELECT * FROM organizations WHERE 1=1"
            params = {}
            
            if plan:
                query += " AND plan = :plan"
                params["plan"] = plan
            
            if search:
                query += " AND (name ILIKE :search OR id::text ILIKE :search)"
                params["search"] = f"%{search}%"
            
            query += " ORDER BY created_at DESC LIMIT :limit OFFSET :skip"
            params["limit"] = limit
            params["skip"] = skip
            
            result = await db.execute(text(query), params)
            organizations = []
            
            for row in result:
                org_data = {
                    "id": str(row.id),
                    "name": row.name,
                    "plan": row.plan,
                    "created_at": row.created_at.isoformat(),
                    "updated_at": row.updated_at.isoformat() if row.updated_at else None,
                    "settings": row.settings
                }
                
                # Get user count for this organization
                user_count = await db.execute(
                    text("SELECT COUNT(*) FROM users WHERE organization_id = :org_id"),
                    {"org_id": row.id}
                )
                org_data["user_count"] = user_count.scalar()
                
                # Get deck count
                deck_count = await db.execute(
                    text("""
                        SELECT COUNT(*) FROM decks d 
                        JOIN projects p ON d.project_id = p.id 
                        WHERE p.organization_id = :org_id
                    """),
                    {"org_id": row.id}
                )
                org_data["deck_count"] = deck_count.scalar()
                
                organizations.append(org_data)
            
            # Get total count for pagination
            total_query = "SELECT COUNT(*) FROM organizations WHERE 1=1"
            if plan:
                total_query += " AND plan = :plan"
            if search:
                total_query += " AND (name ILIKE :search OR id::text ILIKE :search)"
            
            total_result = await db.execute(text(total_query), params)
            total_count = total_result.scalar()
            
            span.set_attributes({
                "admin.organizations.count": len(organizations),
                "admin.organizations.total": total_count,
            })
            
            return {
                "organizations": organizations,
                "pagination": {
                    "skip": skip,
                    "limit": limit,
                    "total": total_count,
                    "has_more": skip + limit < total_count
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to list organizations: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to list organizations")


@router.get("/organizations/{organization_id}")
async def get_organization_details(
    organization_id: str,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed information about an organization"""
    with tracer.start_as_current_span("admin_get_organization") as span:
        try:
            # Get organization
            org_result = await db.execute(
                text("SELECT * FROM organizations WHERE id = :org_id"),
                {"org_id": organization_id}
            )
            org = org_result.first()
            
            if not org:
                raise HTTPException(status_code=404, detail="Organization not found")
            
            # Get users
            users_result = await db.execute(
                text("SELECT id, email, name, role, is_active, created_at, last_login FROM users WHERE organization_id = :org_id"),
                {"org_id": organization_id}
            )
            users = [
                {
                    "id": str(row.id),
                    "email": row.email,
                    "name": row.name,
                    "role": row.role,
                    "is_active": row.is_active,
                    "created_at": row.created_at.isoformat(),
                    "last_login": row.last_login.isoformat() if row.last_login else None
                }
                for row in users_result
            ]
            
            # Get usage summary
            usage_service = UsageTrackingService(db)
            usage_summary = await usage_service.get_organization_usage_summary(organization_id)
            
            # Get subscription info
            subscription_result = await db.execute(
                text("SELECT * FROM subscriptions WHERE organization_id = :org_id ORDER BY created_at DESC LIMIT 1"),
                {"org_id": organization_id}
            )
            subscription = subscription_result.first()
            subscription_data = None
            
            if subscription:
                subscription_data = {
                    "id": str(subscription.id),
                    "stripe_subscription_id": subscription.stripe_subscription_id,
                    "status": subscription.status,
                    "current_period_start": subscription.current_period_start.isoformat() if subscription.current_period_start else None,
                    "current_period_end": subscription.current_period_end.isoformat() if subscription.current_period_end else None,
                    "created_at": subscription.created_at.isoformat()
                }
            
            span.set_attributes({
                "admin.organization.id": organization_id,
                "admin.organization.plan": org.plan,
                "admin.organization.users": len(users),
            })
            
            return {
                "organization": {
                    "id": str(org.id),
                    "name": org.name,
                    "plan": org.plan,
                    "created_at": org.created_at.isoformat(),
                    "updated_at": org.updated_at.isoformat() if org.updated_at else None,
                    "settings": org.settings
                },
                "users": users,
                "usage": usage_summary,
                "subscription": subscription_data
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Failed to get organization details: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to get organization details")


@router.put("/organizations/{organization_id}/plan")
async def update_organization_plan(
    organization_id: str,
    plan_data: Dict[str, Any],
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update organization plan"""
    with tracer.start_as_current_span("admin_update_plan") as span:
        try:
            new_plan = plan_data.get("plan")
            if new_plan not in ["free", "pro", "enterprise"]:
                raise HTTPException(status_code=400, detail="Invalid plan")
            
            # Update organization plan
            await db.execute(
                text("UPDATE organizations SET plan = :plan, updated_at = :now WHERE id = :org_id"),
                {
                    "plan": new_plan,
                    "now": datetime.utcnow(),
                    "org_id": organization_id
                }
            )
            
            # Log the change
            logger.info(
                f"Admin {admin_user.email} changed organization {organization_id} plan to {new_plan}"
            )
            
            await db.commit()
            
            span.set_attributes({
                "admin.plan_change.organization": organization_id,
                "admin.plan_change.new_plan": new_plan,
                "admin.plan_change.admin": admin_user.email,
            })
            
            return {"success": True, "new_plan": new_plan}
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Failed to update organization plan: {e}", exc_info=True)
            await db.rollback()
            raise HTTPException(status_code=500, detail="Failed to update plan")


@router.get("/system/health")
async def system_health_check(
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Comprehensive system health check for admins"""
    with tracer.start_as_current_span("admin_system_health") as span:
        try:
            health_data = {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_status": "healthy",
                "components": {}
            }
            
            # Database health
            try:
                db_start = datetime.utcnow()
                await db.execute(text("SELECT 1"))
                db_duration = (datetime.utcnow() - db_start).total_seconds() * 1000
                
                health_data["components"]["database"] = {
                    "status": "healthy",
                    "response_time_ms": round(db_duration, 2)
                }
            except Exception as e:
                health_data["components"]["database"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_data["overall_status"] = "degraded"
            
            # Redis health
            try:
                import redis
                from app.core.config import get_settings
                settings = get_settings()
                
                redis_start = datetime.utcnow()
                redis_client = redis.from_url(settings.REDIS_URL)
                redis_client.ping()
                redis_duration = (datetime.utcnow() - redis_start).total_seconds() * 1000
                
                health_data["components"]["redis"] = {
                    "status": "healthy",
                    "response_time_ms": round(redis_duration, 2)
                }
            except Exception as e:
                health_data["components"]["redis"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_data["overall_status"] = "degraded"
            
            # System resources
            try:
                import psutil
                
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                health_data["components"]["system"] = {
                    "status": "healthy" if cpu_percent < 80 and memory.percent < 80 else "warning",
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory.percent,
                    "disk_percent": round((disk.used / disk.total) * 100, 2)
                }
                
                if cpu_percent > 90 or memory.percent > 90:
                    health_data["overall_status"] = "degraded"
                    
            except Exception as e:
                health_data["components"]["system"] = {
                    "status": "unknown",
                    "error": str(e)
                }
            
            span.set_attributes({
                "admin.health.overall": health_data["overall_status"],
                "admin.health.database": health_data["components"].get("database", {}).get("status", "unknown"),
                "admin.health.redis": health_data["components"].get("redis", {}).get("status", "unknown"),
            })
            
            return health_data
            
        except Exception as e:
            logger.error(f"System health check failed: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Health check failed")


@router.get("/analytics")
async def system_analytics(
    days: int = Query(7, ge=1, le=90),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get system analytics and trends"""
    with tracer.start_as_current_span("admin_analytics") as span:
        try:
            since = datetime.utcnow() - timedelta(days=days)
            
            analytics = {
                "period": f"{days} days",
                "start_date": since.isoformat(),
                "end_date": datetime.utcnow().isoformat(),
                "metrics": {}
            }
            
            # User growth
            user_growth = await db.execute(
                text("""
                    SELECT DATE(created_at) as date, COUNT(*) as count 
                    FROM users 
                    WHERE created_at >= :since 
                    GROUP BY DATE(created_at) 
                    ORDER BY date
                """),
                {"since": since}
            )
            analytics["metrics"]["user_growth"] = [
                {"date": row.date.isoformat(), "count": row.count}
                for row in user_growth
            ]
            
            # Deck creation trends
            deck_trends = await db.execute(
                text("""
                    SELECT DATE(created_at) as date, COUNT(*) as count 
                    FROM decks 
                    WHERE created_at >= :since 
                    GROUP BY DATE(created_at) 
                    ORDER BY date
                """),
                {"since": since}
            )
            analytics["metrics"]["deck_creation"] = [
                {"date": row.date.isoformat(), "count": row.count}
                for row in deck_trends
            ]
            
            # Usage trends by type
            usage_trends = await db.execute(
                text("""
                    SELECT DATE(created_at) as date, usage_type, SUM(amount) as total 
                    FROM usage_records 
                    WHERE created_at >= :since 
                    GROUP BY DATE(created_at), usage_type 
                    ORDER BY date, usage_type
                """),
                {"since": since}
            )
            
            usage_by_type = {}
            for row in usage_trends:
                if row.usage_type not in usage_by_type:
                    usage_by_type[row.usage_type] = []
                usage_by_type[row.usage_type].append({
                    "date": row.date.isoformat(),
                    "total": row.total
                })
            
            analytics["metrics"]["usage_trends"] = usage_by_type
            
            # Plan distribution trends
            plan_trends = await db.execute(
                text("""
                    SELECT DATE(created_at) as date, plan, COUNT(*) as count 
                    FROM organizations 
                    WHERE created_at >= :since 
                    GROUP BY DATE(created_at), plan 
                    ORDER BY date, plan
                """),
                {"since": since}
            )
            
            plans_by_date = {}
            for row in plan_trends:
                date_str = row.date.isoformat()
                if date_str not in plans_by_date:
                    plans_by_date[date_str] = {}
                plans_by_date[date_str][row.plan] = row.count
            
            analytics["metrics"]["plan_trends"] = plans_by_date
            
            span.set_attributes({
                "admin.analytics.period_days": days,
                "admin.analytics.user_signups": len(analytics["metrics"]["user_growth"]),
                "admin.analytics.deck_creations": len(analytics["metrics"]["deck_creation"]),
            })
            
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to get analytics: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to get analytics")


@router.post("/maintenance/cleanup")
async def perform_maintenance_cleanup(
    cleanup_data: Dict[str, Any],
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Perform system maintenance cleanup"""
    with tracer.start_as_current_span("admin_maintenance_cleanup") as span:
        try:
            cleanup_actions = cleanup_data.get("actions", [])
            results = {}
            
            for action in cleanup_actions:
                if action == "old_usage_records":
                    # Clean up usage records older than 90 days
                    cutoff = datetime.utcnow() - timedelta(days=90)
                    result = await db.execute(
                        text("DELETE FROM usage_records WHERE created_at < :cutoff"),
                        {"cutoff": cutoff}
                    )
                    results["old_usage_records"] = f"Deleted {result.rowcount} records"
                
                elif action == "inactive_users":
                    # Find users inactive for 6+ months (but don't delete, just flag)
                    cutoff = datetime.utcnow() - timedelta(days=180)
                    result = await db.execute(
                        text("""
                            UPDATE users 
                            SET is_active = false 
                            WHERE last_login < :cutoff 
                            AND is_active = true
                        """),
                        {"cutoff": cutoff}
                    )
                    results["inactive_users"] = f"Deactivated {result.rowcount} users"
                
                elif action == "orphaned_files":
                    # Find files not referenced by any deck/slide
                    result = await db.execute(
                        text("""
                            SELECT COUNT(*) FROM files f 
                            WHERE NOT EXISTS (
                                SELECT 1 FROM slides s 
                                WHERE s.content::text LIKE '%' || f.filename || '%'
                            )
                        """)
                    )
                    orphaned_count = result.scalar()
                    results["orphaned_files"] = f"Found {orphaned_count} orphaned files (not deleted)"
            
            await db.commit()
            
            logger.info(
                f"Admin {admin_user.email} performed maintenance cleanup",
                extra={"actions": cleanup_actions, "results": results}
            )
            
            span.set_attributes({
                "admin.maintenance.actions": len(cleanup_actions),
                "admin.maintenance.admin": admin_user.email,
            })
            
            return {
                "success": True,
                "timestamp": datetime.utcnow().isoformat(),
                "results": results
            }
            
        except Exception as e:
            logger.error(f"Maintenance cleanup failed: {e}", exc_info=True)
            await db.rollback()
            raise HTTPException(status_code=500, detail="Cleanup failed")


@router.get("/logs")
async def get_system_logs(
    level: str = Query("INFO", regex="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$"),
    limit: int = Query(100, ge=1, le=1000),
    admin_user: User = Depends(require_admin)
):
    """Get recent system logs (placeholder - would integrate with log aggregation)"""
    with tracer.start_as_current_span("admin_get_logs") as span:
        try:
            # This is a placeholder implementation
            # In production, this would integrate with your log aggregation system
            # (ELK Stack, Grafana Loki, CloudWatch, etc.)
            
            logs = [
                {
                    "timestamp": (datetime.utcnow() - timedelta(minutes=i)).isoformat(),
                    "level": "INFO",
                    "message": f"Sample log message {i}",
                    "service": "vkarma-api",
                    "correlation_id": f"corr-{i}"
                }
                for i in range(min(limit, 50))
            ]
            
            span.set_attributes({
                "admin.logs.level": level,
                "admin.logs.count": len(logs),
            })
            
            return {
                "logs": logs,
                "level": level,
                "limit": limit,
                "note": "This is a placeholder implementation. Integrate with your log aggregation system."
            }
            
        except Exception as e:
            logger.error(f"Failed to get logs: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to get logs")