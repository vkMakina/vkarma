"""
OpenTelemetry configuration for VKarma API
"""
import logging
import os
from typing import Optional

from opentelemetry import trace, metrics
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from prometheus_client import start_http_server

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


def get_resource() -> Resource:
    """Create OpenTelemetry resource with service information"""
    return Resource.create({
        "service.name": "vkarma-api",
        "service.version": "1.0.0",
        "service.environment": settings.ENVIRONMENT,
        "service.instance.id": os.environ.get("HOSTNAME", "unknown"),
    })


def setup_tracing() -> None:
    """Configure distributed tracing"""
    resource = get_resource()
    
    # Set up tracer provider
    tracer_provider = TracerProvider(resource=resource)
    trace.set_tracer_provider(tracer_provider)
    
    # Configure exporters based on environment
    if settings.ENVIRONMENT == "production":
        # Use OTLP exporter for production (compatible with most observability platforms)
        otlp_exporter = OTLPSpanExporter(
            endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"),
            headers={"Authorization": f"Bearer {os.environ.get('OTEL_EXPORTER_OTLP_HEADERS', '')}"}
        )
        tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
    else:
        # Use Jaeger for development
        jaeger_exporter = JaegerExporter(
            agent_host_name=os.environ.get("JAEGER_AGENT_HOST", "localhost"),
            agent_port=int(os.environ.get("JAEGER_AGENT_PORT", "6831")),
        )
        tracer_provider.add_span_processor(BatchSpanProcessor(jaeger_exporter))
    
    logger.info("Distributed tracing configured")


def setup_metrics() -> None:
    """Configure metrics collection"""
    resource = get_resource()
    
    # Set up metric readers
    readers = []
    
    # Prometheus metrics for scraping
    prometheus_reader = PrometheusMetricReader()
    readers.append(prometheus_reader)
    
    # OTLP metrics for production
    if settings.ENVIRONMENT == "production":
        otlp_reader = PeriodicExportingMetricReader(
            OTLPMetricExporter(
                endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"),
                headers={"Authorization": f"Bearer {os.environ.get('OTEL_EXPORTER_OTLP_HEADERS', '')}"}
            ),
            export_interval_millis=60000,  # Export every 60 seconds
        )
        readers.append(otlp_reader)
    
    # Set up meter provider
    meter_provider = MeterProvider(resource=resource, metric_readers=readers)
    metrics.set_meter_provider(meter_provider)
    
    # Start Prometheus metrics server
    prometheus_port = int(os.environ.get("PROMETHEUS_PORT", "8001"))
    start_http_server(prometheus_port)
    
    logger.info(f"Metrics collection configured, Prometheus server on port {prometheus_port}")


def setup_auto_instrumentation() -> None:
    """Configure automatic instrumentation for common libraries"""
    
    # FastAPI instrumentation
    FastAPIInstrumentor.instrument()
    
    # SQLAlchemy instrumentation
    SQLAlchemyInstrumentor.instrument()
    
    # Redis instrumentation
    RedisInstrumentor.instrument()
    
    # HTTP requests instrumentation
    RequestsInstrumentor.instrument()
    
    logger.info("Auto-instrumentation configured")


def setup_observability() -> None:
    """Initialize complete observability stack"""
    try:
        setup_tracing()
        setup_metrics()
        setup_auto_instrumentation()
        logger.info("OpenTelemetry observability initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize observability: {e}")
        # Don't fail application startup due to observability issues
        pass


def get_tracer(name: str) -> trace.Tracer:
    """Get a tracer instance"""
    return trace.get_tracer(name)


def get_meter(name: str) -> metrics.Meter:
    """Get a meter instance"""
    return metrics.get_meter(name)


# Create global instances
tracer = get_tracer("vkarma.api")
meter = get_meter("vkarma.api")

# Create custom metrics
request_counter = meter.create_counter(
    name="http_requests_total",
    description="Total number of HTTP requests",
)

request_duration = meter.create_histogram(
    name="http_request_duration_seconds",
    description="HTTP request duration in seconds",
)

database_operations = meter.create_counter(
    name="database_operations_total",
    description="Total number of database operations",
)

ai_requests = meter.create_counter(
    name="ai_requests_total",
    description="Total number of AI service requests",
)

file_operations = meter.create_counter(
    name="file_operations_total",
    description="Total number of file operations",
)

export_operations = meter.create_counter(
    name="export_operations_total",
    description="Total number of export operations",
)

active_users = meter.create_up_down_counter(
    name="active_users",
    description="Number of currently active users",
)

memory_usage = meter.create_observable_gauge(
    name="memory_usage_bytes",
    description="Current memory usage in bytes",
)

cpu_usage = meter.create_observable_gauge(
    name="cpu_usage_percent",
    description="Current CPU usage percentage",
)