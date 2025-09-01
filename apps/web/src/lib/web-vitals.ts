/**
 * Web Vitals monitoring for VKarma
 */
import { getCLS, getFID, getFCP, getLCP, getTTFB, Metric } from 'web-vitals'
import { tracking } from './observability'

// Web Vitals thresholds
const VITALS_THRESHOLDS = {
  CLS: { good: 0.1, poor: 0.25 },
  FID: { good: 100, poor: 300 },
  FCP: { good: 1800, poor: 3000 },
  LCP: { good: 2500, poor: 4000 },
  TTFB: { good: 800, poor: 1800 },
}

function sendToAnalytics(metric: Metric) {
  // Get threshold classification
  const threshold = VITALS_THRESHOLDS[metric.name as keyof typeof VITALS_THRESHOLDS]
  let rating = 'good'
  
  if (threshold) {
    if (metric.value > threshold.poor) {
      rating = 'poor'
    } else if (metric.value > threshold.good) {
      rating = 'needs-improvement'
    }
  }

  // Track performance metric
  tracking.trackPerformance(`web_vitals_${metric.name.toLowerCase()}`, metric.value)

  // Send to observability backend
  if (typeof window !== 'undefined') {
    // Log to console in development
    if (process.env.NODE_ENV === 'development') {
      console.log(`Web Vital - ${metric.name}:`, {
        value: metric.value,
        rating,
        delta: metric.delta,
        id: metric.id,
      })
    }

    // Send to monitoring service
    fetch('/api/analytics/web-vitals', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        name: metric.name,
        value: metric.value,
        rating,
        delta: metric.delta,
        id: metric.id,
        url: window.location.href,
        userAgent: navigator.userAgent,
        timestamp: Date.now(),
      }),
    }).catch((error) => {
      console.error('Failed to send web vitals:', error)
    })
  }
}

export function initializeWebVitals() {
  // Only run in browser
  if (typeof window === 'undefined') return

  // Collect all Web Vitals
  getCLS(sendToAnalytics)
  getFID(sendToAnalytics)
  getFCP(sendToAnalytics)
  getLCP(sendToAnalytics)
  getTTFB(sendToAnalytics)

  console.log('Web Vitals monitoring initialized')
}

// Custom performance monitoring
export const performance = {
  // Mark the start of an operation
  mark: (name: string) => {
    if (typeof window !== 'undefined' && window.performance) {
      window.performance.mark(`${name}-start`)
    }
  },

  // Mark the end and measure duration
  measure: (name: string) => {
    if (typeof window !== 'undefined' && window.performance) {
      window.performance.mark(`${name}-end`)
      
      try {
        const measure = window.performance.measure(
          name,
          `${name}-start`,
          `${name}-end`
        )
        
        // Track the performance metric
        tracking.trackPerformance(name, measure.duration)
        
        return measure.duration
      } catch (error) {
        console.error(`Failed to measure ${name}:`, error)
        return 0
      }
    }
    return 0
  },

  // Time an async operation
  timeAsync: async <T>(name: string, operation: () => Promise<T>): Promise<T> => {
    performance.mark(name)
    
    try {
      const result = await operation()
      performance.measure(name)
      return result
    } catch (error) {
      performance.measure(name)
      throw error
    }
  },

  // Time a synchronous operation
  timeSync: <T>(name: string, operation: () => T): T => {
    performance.mark(name)
    
    try {
      const result = operation()
      performance.measure(name)
      return result
    } catch (error) {
      performance.measure(name)
      throw error
    }
  },
}