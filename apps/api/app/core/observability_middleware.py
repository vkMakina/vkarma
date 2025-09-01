"""
Custom middleware for observability and monitoring
"""
import time
import psutil
from typing import Callable
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.observability import (
    tracer, request_counter, request_duration, 
    active_users, memory_usage, cpu_usage
)


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Middleware for collecting metrics and tracing"""
    
    def __init__(self, app: FastAPI):
        super().__init__(app)
        self.active_requests = 0
        
        # Register system metrics callbacks
        memory_usage.set_callback(self._get_memory_usage)
        cpu_usage.set_callback(self._get_cpu_usage)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # Start a new span for the request
        with tracer.start_as_current_span(
            f"{request.method} {request.url.path}",
            attributes={
                "http.method": request.method,
                "http.url": str(request.url),
                "http.scheme": request.url.scheme,
                "http.host": request.url.hostname,
                "http.target": request.url.path,
                "http.user_agent": request.headers.get("user-agent", ""),
                "user.id": getattr(request.state, "user_id", None),
                "organization.id": getattr(request.state, "organization_id", None),
            }
        ) as span:
            
            # Increment active requests
            self.active_requests += 1
            active_users.add(1)
            
            try:
                # Process the request
                response = await call_next(request)
                
                # Calculate duration
                duration = time.time() - start_time
                
                # Record metrics
                labels = {
                    "method": request.method,
                    "endpoint": request.url.path,
                    "status_code": str(response.status_code),
                }
                
                request_counter.add(1, labels)
                request_duration.record(duration, labels)
                
                # Add span attributes
                span.set_attributes({
                    "http.status_code": response.status_code,
                    "http.response.size": response.headers.get("content-length", 0),
                    "request.duration": duration,
                })
                
                # Set span status
                if response.status_code >= 400:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, f"HTTP {response.status_code}")
                    )
                
                return response
                
            except Exception as e:
                # Record error metrics
                labels = {
                    "method": request.method,
                    "endpoint": request.url.path,
                    "status_code": "500",
                    "error_type": type(e).__name__,
                }
                request_counter.add(1, labels)
                
                # Add error to span
                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                
                raise
            
            finally:
                # Decrement active requests
                self.active_requests -= 1
                active_users.add(-1)
    
    def _get_memory_usage(self):
        """Get current memory usage"""
        process = psutil.Process()
        return [{"value": process.memory_info().rss}]
    
    def _get_cpu_usage(self):
        """Get current CPU usage"""
        return [{"value": psutil.cpu_percent()}]


class DatabaseObservabilityMixin:
    """Mixin for adding database operation observability"""
    
    @staticmethod
    def record_database_operation(operation: str, table: str, duration: float, success: bool = True):
        """Record database operation metrics"""
        from app.core.observability import database_operations
        
        labels = {
            "operation": operation,
            "table": table,
            "success": str(success).lower(),
        }
        database_operations.add(1, labels)


class AIServiceObservabilityMixin:
    """Mixin for adding AI service observability"""
    
    @staticmethod
    def record_ai_request(service: str, model: str, duration: float, success: bool = True, tokens: int = 0):
        """Record AI service request metrics"""
        from app.core.observability import ai_requests
        
        labels = {
            "service": service,
            "model": model,
            "success": str(success).lower(),
        }
        ai_requests.add(1, labels)
        
        # Record additional AI-specific metrics
        from app.core.observability import meter
        
        ai_duration = meter.create_histogram(
            name="ai_request_duration_seconds",
            description="AI request duration in seconds",
        )
        ai_duration.record(duration, labels)
        
        if tokens > 0:
            ai_tokens = meter.create_counter(
                name="ai_tokens_consumed_total",
                description="Total AI tokens consumed",
            )
            ai_tokens.add(tokens, labels)


class FileOperationObservabilityMixin:
    """Mixin for adding file operation observability"""
    
    @staticmethod
    def record_file_operation(operation: str, file_type: str, size: int, duration: float, success: bool = True):
        """Record file operation metrics"""
        from app.core.observability import file_operations
        
        labels = {
            "operation": operation,
            "file_type": file_type,
            "success": str(success).lower(),
        }
        file_operations.add(1, labels)
        
        # Record file-specific metrics
        from app.core.observability import meter
        
        file_size = meter.create_histogram(
            name="file_operation_size_bytes",
            description="File operation size in bytes",
        )
        file_size.record(size, labels)
        
        file_duration = meter.create_histogram(
            name="file_operation_duration_seconds",
            description="File operation duration in seconds",
        )
        file_duration.record(duration, labels)


class ExportObservabilityMixin:
    """Mixin for adding export operation observability"""
    
    @staticmethod
    def record_export_operation(format: str, slides_count: int, duration: float, success: bool = True):
        """Record export operation metrics"""
        from app.core.observability import export_operations
        
        labels = {
            "format": format,
            "success": str(success).lower(),
        }
        export_operations.add(1, labels)
        
        # Record export-specific metrics
        from app.core.observability import meter
        
        export_duration = meter.create_histogram(
            name="export_duration_seconds",
            description="Export operation duration in seconds",
        )
        export_duration.record(duration, labels)
        
        slides_exported = meter.create_histogram(
            name="slides_exported_count",
            description="Number of slides exported",
        )
        slides_exported.record(slides_count, labels)