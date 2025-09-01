/**
 * Billing service for frontend Stripe integration
 */
import { loadStripe } from '@stripe/stripe-js'

const stripePromise = loadStripe(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY!)

export interface Plan {
  id: string
  name: string
  description: string
  price: number
  billing_period: string
  stripe_price_id?: string
  features: string[]
  limits: {
    slides_per_month: number
    exports_per_month: number
    storage_mb: number
    collaborators: number
  }
}

export interface BillingInfo {
  plan: string
  customer_id?: string
  subscription?: any
  upcoming_invoice?: any
  status: string
}

class BillingService {
  private apiUrl: string

  constructor() {
    this.apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
  }

  async getPlans(): Promise<Plan[]> {
    const response = await fetch(`${this.apiUrl}/api/billing/plans`)
    if (!response.ok) {
      throw new Error('Failed to fetch plans')
    }
    const data = await response.json()
    return data.plans
  }

  async getBillingInfo(): Promise<BillingInfo> {
    const response = await fetch(`${this.apiUrl}/api/billing/billing-info`, {
      headers: {
        'Authorization': `Bearer ${await this.getAccessToken()}`
      }
    })
    if (!response.ok) {
      throw new Error('Failed to fetch billing info')
    }
    return response.json()
  }

  async createCheckoutSession(
    priceId: string,
    successUrl: string,
    cancelUrl: string,
    trialDays?: number
  ): Promise<string> {
    const response = await fetch(`${this.apiUrl}/api/billing/checkout-session`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${await this.getAccessToken()}`
      },
      body: JSON.stringify({
        price_id: priceId,
        success_url: successUrl,
        cancel_url: cancelUrl,
        trial_days: trialDays
      })
    })

    if (!response.ok) {
      throw new Error('Failed to create checkout session')
    }

    const data = await response.json()
    return data.url
  }

  async createPortalSession(returnUrl: string): Promise<string> {
    const response = await fetch(`${this.apiUrl}/api/billing/portal-session`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${await this.getAccessToken()}`
      },
      body: JSON.stringify({ return_url: returnUrl })
    })

    if (!response.ok) {
      throw new Error('Failed to create portal session')
    }

    const data = await response.json()
    return data.url
  }

  async cancelSubscription(subscriptionId: string, atPeriodEnd: boolean = true): Promise<any> {
    const response = await fetch(`${this.apiUrl}/api/billing/subscriptions/${subscriptionId}`, {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${await this.getAccessToken()}`
      },
      body: JSON.stringify({ at_period_end: atPeriodEnd })
    })

    if (!response.ok) {
      throw new Error('Failed to cancel subscription')
    }

    return response.json()
  }

  async getUpcomingInvoice(): Promise<any> {
    const response = await fetch(`${this.apiUrl}/api/billing/upcoming-invoice`, {
      headers: {
        'Authorization': `Bearer ${await this.getAccessToken()}`
      }
    })

    if (!response.ok) {
      throw new Error('Failed to fetch upcoming invoice')
    }

    const data = await response.json()
    return data.invoice
  }

  async redirectToCheckout(priceId: string, trialDays?: number): Promise<void> {
    const stripe = await stripePromise
    if (!stripe) {
      throw new Error('Stripe not loaded')
    }

    const currentUrl = window.location.origin
    const successUrl = `${currentUrl}/dashboard/billing/success`
    const cancelUrl = `${currentUrl}/dashboard/billing/cancel`

    const checkoutUrl = await this.createCheckoutSession(
      priceId,
      successUrl,
      cancelUrl,
      trialDays
    )

    window.location.href = checkoutUrl
  }

  async redirectToBillingPortal(): Promise<void> {
    const returnUrl = window.location.href
    const portalUrl = await this.createPortalSession(returnUrl)
    window.location.href = portalUrl
  }

  private async getAccessToken(): Promise<string> {
    // This should integrate with your auth system
    // For NextAuth.js, you might use getSession()
    const { getSession } = await import('next-auth/react')
    const session = await getSession()
    return session?.accessToken || ''
  }

  formatPrice(price: number, currency: string = 'USD'): string {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: currency,
    }).format(price)
  }

  getStripe() {
    return stripePromise
  }
}

export const billingService = new BillingService()
export default billingService