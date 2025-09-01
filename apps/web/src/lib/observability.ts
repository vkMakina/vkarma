/**
 * OpenTelemetry configuration for VKarma Web frontend
 */
import { WebSDK } from '@opentelemetry/sdk-web'
import { getWebAutoInstrumentations } from '@opentelemetry/auto-instrumentations-web'
import { Resource } from '@opentelemetry/resources'
import { SemanticResourceAttributes } from '@opentelemetry/semantic-conventions'
import { JaegerExporter } from '@opentelemetry/exporter-jaeger'
import { BatchSpanProcessor } from '@opentelemetry/sdk-web'

// Configuration
const SERVICE_NAME = 'vkarma-web'
const SERVICE_VERSION = '1.0.0'

export function initializeObservability() {
  // Only initialize in browser environment
  if (typeof window === 'undefined') return

  const resource = new Resource({
    [SemanticResourceAttributes.SERVICE_NAME]: SERVICE_NAME,
    [SemanticResourceAttributes.SERVICE_VERSION]: SERVICE_VERSION,
    [SemanticResourceAttributes.SERVICE_INSTANCE_ID]: window.location.hostname,
    [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: process.env.NODE_ENV,
  })

  // Configure span processor and exporter
  let spanProcessor
  
  if (process.env.NODE_ENV === 'production') {
    // Use OTLP exporter for production
    spanProcessor = new BatchSpanProcessor(
      new (require('@opentelemetry/exporter-otlp-http')).OTLPTraceExporter({
        url: process.env.NEXT_PUBLIC_OTEL_EXPORTER_OTLP_TRACES_ENDPOINT || 'http://localhost:4318/v1/traces',
      })
    )
  } else {
    // Use Jaeger for development
    spanProcessor = new BatchSpanProcessor(
      new JaegerExporter({
        endpoint: process.env.NEXT_PUBLIC_JAEGER_ENDPOINT || 'http://localhost:14268/api/traces',
      })
    )
  }

  // Initialize SDK
  const sdk = new WebSDK({
    resource,
    spanProcessor,
    instrumentations: [
      getWebAutoInstrumentations({
        '@opentelemetry/instrumentation-fetch': {
          // Add custom attributes to fetch requests
          requestHook: (span, request) => {
            span.setAttributes({
              'http.request.body.size': request.body?.length || 0,
              'user.id': getUserId(),
              'organization.id': getOrganizationId(),
            })
          },
        },
        '@opentelemetry/instrumentation-user-interaction': {
          // Track user interactions
          enabled: true,
        },
        '@opentelemetry/instrumentation-document-load': {
          // Track page load performance
          enabled: true,
        },
      }),
    ],
  })

  // Start the SDK
  sdk.start()

  console.log('OpenTelemetry initialized for VKarma Web')
}

// Helper functions to get user context
function getUserId(): string | undefined {
  if (typeof window === 'undefined') return undefined
  
  try {
    // Get user ID from session storage or auth context
    return sessionStorage.getItem('user_id') || undefined
  } catch {
    return undefined
  }
}

function getOrganizationId(): string | undefined {
  if (typeof window === 'undefined') return undefined
  
  try {
    // Get organization ID from session storage or auth context
    return sessionStorage.getItem('organization_id') || undefined
  } catch {
    return undefined
  }
}

// Custom tracking functions
export const tracking = {
  // Track page views
  trackPageView: (page: string, userId?: string) => {
    if (typeof window === 'undefined') return
    
    const { trace } = require('@opentelemetry/api')
    const tracer = trace.getTracer(SERVICE_NAME)
    
    tracer.startSpan('page_view', {
      attributes: {
        'page.name': page,
        'page.url': window.location.href,
        'user.id': userId || getUserId() || 'anonymous',
      },
    }).end()
  },

  // Track user actions
  trackUserAction: (action: string, details?: Record<string, any>) => {
    if (typeof window === 'undefined') return
    
    const { trace } = require('@opentelemetry/api')
    const tracer = trace.getTracer(SERVICE_NAME)
    
    tracer.startSpan('user_action', {
      attributes: {
        'action.name': action,
        'user.id': getUserId() || 'anonymous',
        ...details,
      },
    }).end()
  },

  // Track errors
  trackError: (error: Error, context?: Record<string, any>) => {
    if (typeof window === 'undefined') return
    
    const { trace } = require('@opentelemetry/api')
    const tracer = trace.getTracer(SERVICE_NAME)
    
    const span = tracer.startSpan('error', {
      attributes: {
        'error.name': error.name,
        'error.message': error.message,
        'error.stack': error.stack || '',
        'user.id': getUserId() || 'anonymous',
        ...context,
      },
    })
    
    span.recordException(error)
    span.end()
  },

  // Track performance metrics
  trackPerformance: (metric: string, value: number, unit: string = 'ms') => {
    if (typeof window === 'undefined') return
    
    const { metrics } = require('@opentelemetry/api')
    const meter = metrics.getMeter(SERVICE_NAME)
    
    const histogram = meter.createHistogram(metric, {
      description: `Performance metric: ${metric}`,
      unit,
    })
    
    histogram.record(value, {
      'user.id': getUserId() || 'anonymous',
      'page.url': window.location.pathname,
    })
  },
}