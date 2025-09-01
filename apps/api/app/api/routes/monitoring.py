"""
Monitoring and health check endpoints
"""
import asyncio
import logging
import psutil
import time
from datetime import datetime, timedelta
from typing import Dict, Any

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.observability import tracer

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/health")
async def health_check():
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "vkarma-api",
        "version": "1.0.0"
    }


@router.get("/health/detailed")
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """Detailed health check with dependency status"""
    with tracer.start_as_current_span("health_check_detailed") as span:
        health_status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "service": "vkarma-api",
            "version": "1.0.0",
            "checks": {}
        }
        
        # Database check
        try:
            start_time = time.time()
            await db.execute(text("SELECT 1"))
            db_duration = time.time() - start_time
            
            health_status["checks"]["database"] = {
                "status": "healthy",
                "response_time_ms": round(db_duration * 1000, 2)
            }
        except Exception as e:
            health_status["checks"]["database"] = {
                "status": "unhealthy",
                "error": str(e)
            }
            health_status["status"] = "unhealthy"
        
        # Redis check
        try:
            from app.core.observability import meter
            import redis
            from app.core.config import get_settings
            
            settings = get_settings()
            start_time = time.time()
            
            redis_client = redis.from_url(settings.REDIS_URL)
            redis_client.ping()
            redis_duration = time.time() - start_time
            
            health_status["checks"]["redis"] = {
                "status": "healthy",
                "response_time_ms": round(redis_duration * 1000, 2)
            }
        except Exception as e:
            health_status["checks"]["redis"] = {
                "status": "unhealthy",
                "error": str(e)
            }
            health_status["status"] = "unhealthy"
        
        # File storage check
        try:
            # This would check S3/MinIO connectivity
            health_status["checks"]["storage"] = {
                "status": "healthy",
                "note": "Storage check not implemented"
            }
        except Exception as e:
            health_status["checks"]["storage"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        span.set_attributes({
            "health.status": health_status["status"],
            "health.database": health_status["checks"]["database"]["status"],
            "health.redis": health_status["checks"]["redis"]["status"],
        })
        
        if health_status["status"] != "healthy":
            raise HTTPException(status_code=503, detail=health_status)
        
        return health_status


@router.get("/metrics/system")
async def system_metrics():
    """Get system performance metrics"""
    with tracer.start_as_current_span("system_metrics") as span:
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            
            # Memory metrics
            memory = psutil.virtual_memory()
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            
            # Process metrics
            process = psutil.Process()
            process_memory = process.memory_info()
            
            metrics = {
                "timestamp": datetime.utcnow().isoformat(),
                "cpu": {
                    "percent": cpu_percent,
                    "count": cpu_count,
                },
                "memory": {
                    "total": memory.total,
                    "available": memory.available,
                    "percent": memory.percent,
                    "used": memory.used,
                },
                "disk": {
                    "total": disk.total,
                    "used": disk.used,
                    "free": disk.free,
                    "percent": (disk.used / disk.total) * 100,
                },
                "process": {
                    "memory_rss": process_memory.rss,
                    "memory_vms": process_memory.vms,
                    "cpu_percent": process.cpu_percent(),
                    "num_threads": process.num_threads(),
                }
            }
            
            span.set_attributes({
                "system.cpu.percent": cpu_percent,
                "system.memory.percent": memory.percent,
                "system.disk.percent": (disk.used / disk.total) * 100,
            })
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to get system metrics: {e}")
            raise HTTPException(status_code=500, detail="Failed to get system metrics")


@router.get("/metrics/application")
async def application_metrics(db: AsyncSession = Depends(get_db)):
    """Get application-specific metrics"""
    with tracer.start_as_current_span("application_metrics") as span:
        try:
            metrics = {
                "timestamp": datetime.utcnow().isoformat(),
                "database": {},
                "usage": {},
                "performance": {}
            }
            
            # Database metrics
            try:
                # Count total records in key tables
                tables = ["organizations", "users", "decks", "slides", "templates"]
                for table in tables:
                    result = await db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                    metrics["database"][f"{table}_count"] = count
                
                # Recent activity (last 24 hours)
                yesterday = datetime.utcnow() - timedelta(days=1)
                recent_users = await db.execute(
                    text("SELECT COUNT(*) FROM users WHERE created_at >= :since"),
                    {"since": yesterday}
                )
                metrics["database"]["new_users_24h"] = recent_users.scalar()
                
                recent_decks = await db.execute(
                    text("SELECT COUNT(*) FROM decks WHERE created_at >= :since"),
                    {"since": yesterday}
                )
                metrics["database"]["new_decks_24h"] = recent_decks.scalar()
                
            except Exception as e:
                logger.error(f"Failed to get database metrics: {e}")
                metrics["database"]["error"] = str(e)
            
            # Usage metrics
            try:
                # This would typically come from your usage tracking service
                last_week = datetime.utcnow() - timedelta(days=7)
                usage_records = await db.execute(
                    text("SELECT usage_type, SUM(amount) FROM usage_records WHERE created_at >= :since GROUP BY usage_type"),
                    {"since": last_week}
                )
                
                for usage_type, total in usage_records:
                    metrics["usage"][f"{usage_type}_7d"] = total
                    
            except Exception as e:
                logger.error(f"Failed to get usage metrics: {e}")
                metrics["usage"]["error"] = str(e)
            
            span.set_attributes({
                "metrics.database.tables": len(metrics["database"]),
                "metrics.usage.types": len(metrics["usage"]),
            })
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to get application metrics: {e}")
            raise HTTPException(status_code=500, detail="Failed to get application metrics")


@router.get("/readiness")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Kubernetes readiness probe endpoint"""
    try:
        # Check database connectivity
        await db.execute(text("SELECT 1"))
        
        # Check if application is ready to serve traffic
        return {"status": "ready"}
        
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Service not ready")


@router.get("/liveness")
async def liveness_check():
    """Kubernetes liveness probe endpoint"""
    # Basic liveness check - if this endpoint returns, the app is alive
    return {"status": "alive"}


@router.post("/metrics/custom")
async def record_custom_metric(metric_data: Dict[str, Any]):
    """Record custom application metrics"""
    with tracer.start_as_current_span("record_custom_metric") as span:
        try:
            # Validate required fields
            required_fields = ["name", "value", "type"]
            for field in required_fields:
                if field not in metric_data:
                    raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
            
            # Record the metric using OpenTelemetry
            from app.core.observability import meter
            
            metric_name = metric_data["name"]
            metric_value = metric_data["value"]
            metric_type = metric_data["type"]
            labels = metric_data.get("labels", {})
            
            if metric_type == "counter":
                counter = meter.create_counter(metric_name)
                counter.add(metric_value, labels)
            elif metric_type == "histogram":
                histogram = meter.create_histogram(metric_name)
                histogram.record(metric_value, labels)
            elif metric_type == "gauge":
                gauge = meter.create_up_down_counter(metric_name)
                gauge.add(metric_value, labels)
            else:
                raise HTTPException(status_code=400, detail="Invalid metric type")
            
            span.set_attributes({
                "metric.name": metric_name,
                "metric.type": metric_type,
                "metric.value": metric_value,
            })
            
            return {"status": "recorded", "metric": metric_name}
            
        except Exception as e:
            logger.error(f"Failed to record custom metric: {e}")
            raise HTTPException(status_code=500, detail="Failed to record metric")


@router.get("/version")
async def version_info():
    """Get application version and build information"""
    import os
    
    return {
        "version": "1.0.0",
        "build_time": os.environ.get("BUILD_TIME", "unknown"),
        "git_commit": os.environ.get("GIT_COMMIT", "unknown"),
        "environment": os.environ.get("ENVIRONMENT", "development"),
        "python_version": os.environ.get("PYTHON_VERSION", "unknown"),
    }