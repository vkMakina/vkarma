# VKarma Monitoring and Observability

This directory contains comprehensive monitoring and observability configuration for VKarma using OpenTelemetry, Prometheus, and Grafana.

## Overview

The monitoring stack provides:

- **Distributed Tracing**: OpenTelemetry with Jaeger/OTLP exporters
- **Metrics Collection**: Prometheus with custom business metrics
- **Visualization**: Grafana dashboards for application and infrastructure monitoring
- **Alerting**: Prometheus AlertManager with Slack notifications
- **Structured Logging**: JSON logs with correlation IDs and context

## Architecture

```mermaid
graph TB
    A[VKarma API] --> B[OpenTelemetry SDK]
    C[VKarma Web] --> D[OpenTelemetry Web SDK]
    
    B --> E[Prometheus Metrics]
    B --> F[Jaeger Traces]
    B --> G[Structured Logs]
    
    D --> H[Web Vitals]
    D --> I[User Analytics]
    
    E --> J[Prometheus Server]
    F --> K[Jaeger/OTLP Collector]
    G --> L[Log Aggregation]
    
    J --> M[Grafana]
    J --> N[AlertManager]
    K --> M
    L --> M
    
    N --> O[Slack Notifications]
```

## Components

### 1. OpenTelemetry Instrumentation

**Backend (`apps/api/app/core/observability.py`)**
- Automatic instrumentation for FastAPI, SQLAlchemy, Redis
- Custom metrics for business operations
- Distributed tracing with correlation IDs
- Performance monitoring for AI services

**Frontend (`apps/web/src/lib/observability.ts`)**
- Web SDK with automatic instrumentation
- User interaction tracking
- Performance monitoring with Web Vitals
- Error tracking and reporting

### 2. Metrics Collection

**Application Metrics:**
- HTTP request rates, response times, error rates
- Database operation counts and performance
- AI service usage and performance
- File operations and export metrics
- User activity and engagement

**System Metrics:**
- CPU, memory, disk usage
- Network performance
- Container resource utilization
- Kubernetes cluster health

### 3. Health Checks

**Endpoints:**
- `/health` - Basic health check
- `/health/detailed` - Comprehensive dependency checks
- `/readiness` - Kubernetes readiness probe
- `/liveness` - Kubernetes liveness probe
- `/metrics` - Prometheus metrics endpoint

### 4. Dashboards

**VKarma Application Dashboard (`monitoring/grafana/vkarma-dashboard.json`)**
- Request rate and response time
- Error rate monitoring
- Database and AI service performance
- User activity metrics
- System resource utilization

## Configuration

### Environment Variables

```bash
# OpenTelemetry Configuration
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
OTEL_EXPORTER_OTLP_HEADERS=authorization=Bearer <token>
JAEGER_AGENT_HOST=localhost
JAEGER_AGENT_PORT=6831

# Prometheus Configuration
PROMETHEUS_PORT=8001

# Log Level
LOG_LEVEL=info
```

### Kubernetes Deployment

**Namespace Setup:**
```bash
kubectl create namespace monitoring
```

**Deploy Prometheus:**
```bash
kubectl apply -f monitoring/k8s/prometheus.yaml
```

**Deploy Grafana:**
```bash
kubectl apply -f monitoring/k8s/grafana.yaml
```

### Docker Compose (Development)

```yaml
version: '3.8'
services:
  prometheus:
    image: prom/prometheus:v2.40.0
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus:/etc/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.enable-lifecycle'

  grafana:
    image: grafana/grafana:9.0.0
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - ./monitoring/grafana:/var/lib/grafana/dashboards
      - grafana-storage:/var/lib/grafana

  jaeger:
    image: jaegertracing/all-in-one:1.40
    ports:
      - "16686:16686"
      - "14268:14268"
      - "6831:6831/udp"
```

## Alerting Rules

### Critical Alerts
- **High Error Rate**: >5% error rate for 2 minutes
- **Database Down**: PostgreSQL unreachable for 1 minute
- **Redis Down**: Redis unreachable for 1 minute
- **Instance Down**: Service unreachable for 1 minute

### Warning Alerts
- **High Response Time**: 95th percentile >2s for 5 minutes
- **High CPU Usage**: >80% for 5 minutes
- **High Memory Usage**: >1GB for 5 minutes
- **AI Service Failures**: >10% failure rate for 2 minutes

### Business Alerts
- **Low User Registrations**: <0.01 registrations/hour for 30 minutes
- **Export Failures**: >15% export failure rate for 5 minutes

## Custom Metrics

### Business Metrics
```python
# API usage
request_counter.add(1, {"endpoint": "/api/decks", "method": "POST"})
request_duration.record(0.123, {"endpoint": "/api/decks"})

# Database operations
database_operations.add(1, {"operation": "insert", "table": "decks"})

# AI service usage
ai_requests.add(1, {"service": "openai", "model": "gpt-4"})

# File operations
file_operations.add(1, {"operation": "upload", "type": "pptx"})

# Export operations
export_operations.add(1, {"format": "pdf", "success": "true"})
```

### Web Vitals
```typescript
// Track Core Web Vitals
getCLS(sendToAnalytics)
getFID(sendToAnalytics) 
getFCP(sendToAnalytics)
getLCP(sendToAnalytics)
getTTFB(sendToAnalytics)

// Custom performance tracking
performance.timeAsync('slide-render', async () => {
  await renderSlide(slide)
})
```

## Access URLs

**Development:**
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001 (admin/admin)
- Jaeger: http://localhost:16686

**Production:**
- Grafana: https://monitoring.vkarma.ai
- Prometheus: Internal only
- Jaeger: Internal only

## Troubleshooting

### Common Issues

**Metrics Not Appearing:**
```bash
# Check if metrics endpoint is accessible
curl http://localhost:8001/metrics

# Verify Prometheus target health
curl http://localhost:9090/targets
```

**Traces Not Showing:**
```bash
# Check Jaeger connectivity
curl http://localhost:14268/api/traces

# Verify OpenTelemetry configuration
kubectl logs -f deployment/vkarma-api | grep -i otel
```

**High Memory Usage:**
```bash
# Check for metric cardinality issues
curl http://localhost:9090/api/v1/label/__name__/values | jq length

# Monitor metric series count
prometheus_tsdb_symbol_table_size_bytes
```

### Performance Optimization

**Reduce Metric Cardinality:**
- Limit label values (avoid user IDs in labels)
- Use histograms instead of many gauges
- Implement metric sampling for high-volume events

**Optimize Trace Sampling:**
```python
# Production sampling configuration
tracer_provider = TracerProvider(
    sampler=TraceIdRatioBasedSampler(0.1)  # Sample 10% of traces
)
```

**Log Optimization:**
```python
# Structured logging with appropriate levels
logger.debug("Detailed debugging info")  # Development only
logger.info("Important application events")  # Always enabled
logger.warning("Potential issues")  # Always enabled
logger.error("Errors requiring attention")  # Always enabled
```

## Security Considerations

### Metrics Security
- Prometheus metrics should not contain sensitive data
- Use internal networks for metrics collection
- Implement authentication for Grafana access

### Trace Security
- Sanitize sensitive data in trace attributes
- Use internal networks for trace collection
- Implement retention policies for trace data

### Log Security
- Redact sensitive information (passwords, tokens)
- Use TLS for log shipping
- Implement log retention and rotation

## Maintenance

### Regular Tasks

**Weekly:**
- Review alert noise and adjust thresholds
- Check dashboard accuracy and relevance
- Monitor storage usage for metrics/traces

**Monthly:**
- Update monitoring stack components
- Review and optimize alerting rules
- Analyze monitoring performance impact

**Quarterly:**
- Audit monitoring coverage
- Review and update dashboards
- Optimize metric retention policies

### Monitoring the Monitoring

**Key Metrics to Track:**
- Prometheus ingestion rate and storage usage
- Grafana query performance
- Alert manager notification success rate
- OpenTelemetry collector performance