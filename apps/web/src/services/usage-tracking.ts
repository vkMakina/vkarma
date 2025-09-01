/**
 * Usage tracking service for frontend
 */

export interface UsageData {
  usage_type: string
  current: number
  limit: number
  unlimited: boolean
  percentage: number
  remaining: number
}

export interface UsageSummary {
  organization_id: string
  plan: string
  usage: Record<string, UsageData>
  generated_at: string
}

export interface QuotaCheck {
  allowed: boolean
  current_usage: number
  limit: number
  remaining: number
  would_exceed?: boolean
}

class UsageTrackingService {
  private apiUrl: string

  constructor() {
    this.apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
  }

  async getUsageSummary(): Promise<UsageSummary> {
    const response = await fetch(`${this.apiUrl}/api/usage/summary`, {
      headers: {
        'Authorization': `Bearer ${await this.getAccessToken()}`
      }
    })

    if (!response.ok) {
      throw new Error('Failed to fetch usage summary')
    }

    return response.json()
  }

  async checkQuota(usageType: string, amount: number = 1): Promise<QuotaCheck> {
    const response = await fetch(
      `${this.apiUrl}/api/usage/quota/${usageType}?amount=${amount}`,
      {
        headers: {
          'Authorization': `Bearer ${await this.getAccessToken()}`
        }
      }
    )

    if (!response.ok) {
      throw new Error('Failed to check quota')
    }

    return response.json()
  }

  async getCurrentUsage(usageType: string): Promise<{ usage_type: string; current_usage: number }> {
    const response = await fetch(`${this.apiUrl}/api/usage/current/${usageType}`, {
      headers: {
        'Authorization': `Bearer ${await this.getAccessToken()}`
      }
    })

    if (!response.ok) {
      throw new Error('Failed to get current usage')
    }

    return response.json()
  }

  async getPlanLimits(): Promise<{ plan: string; limits: Record<string, number> }> {
    const response = await fetch(`${this.apiUrl}/api/usage/limits`, {
      headers: {
        'Authorization': `Bearer ${await this.getAccessToken()}`
      }
    })

    if (!response.ok) {
      throw new Error('Failed to get plan limits')
    }

    return response.json()
  }

  async getUsageHistory(usageType: string, months: number = 12): Promise<any> {
    const response = await fetch(
      `${this.apiUrl}/api/usage/history/${usageType}?months=${months}`,
      {
        headers: {
          'Authorization': `Bearer ${await this.getAccessToken()}`
        }
      }
    )

    if (!response.ok) {
      throw new Error('Failed to get usage history')
    }

    return response.json()
  }

  async getUsageAnalytics(): Promise<any> {
    const response = await fetch(`${this.apiUrl}/api/usage/analytics`, {
      headers: {
        'Authorization': `Bearer ${await this.getAccessToken()}`
      }
    })

    if (!response.ok) {
      throw new Error('Failed to get usage analytics')
    }

    return response.json()
  }

  private async getAccessToken(): Promise<string> {
    // This should integrate with your auth system
    const { getSession } = await import('next-auth/react')
    const session = await getSession()
    return session?.accessToken || ''
  }

  formatUsage(current: number, limit: number, type: string): string {
    if (limit === -1) {
      return `${this.formatNumber(current)} (Unlimited)`
    }

    const percentage = Math.round((current / limit) * 100)
    return `${this.formatNumber(current)} / ${this.formatNumber(limit)} (${percentage}%)`
  }

  formatNumber(num: number): string {
    if (num >= 1024 * 1024 * 1024) {
      return `${(num / (1024 * 1024 * 1024)).toFixed(1)}GB`
    } else if (num >= 1024 * 1024) {
      return `${(num / (1024 * 1024)).toFixed(1)}MB`
    } else if (num >= 1024) {
      return `${(num / 1024).toFixed(1)}KB`
    } else {
      return num.toLocaleString()
    }
  }

  getUsageColor(percentage: number): string {
    if (percentage >= 90) return 'text-red-600'
    if (percentage >= 75) return 'text-orange-600'
    if (percentage >= 50) return 'text-yellow-600'
    return 'text-green-600'
  }

  getProgressColor(percentage: number): string {
    if (percentage >= 90) return 'bg-red-500'
    if (percentage >= 75) return 'bg-orange-500'
    if (percentage >= 50) return 'bg-yellow-500'
    return 'bg-green-500'
  }
}

export const usageTrackingService = new UsageTrackingService()
export default usageTrackingService