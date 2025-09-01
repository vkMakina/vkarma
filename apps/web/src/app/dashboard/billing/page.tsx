/**
 * Billing and subscription management page
 */
'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { 
  CreditCard, 
  Check, 
  X, 
  AlertCircle, 
  Calendar,
  DollarSign,
  Users,
  Database,
  FileText
} from 'lucide-react'
import billingService, { Plan, BillingInfo } from '@/services/billing'

export default function BillingPage() {
  const [plans, setPlans] = useState<Plan[]>([])
  const [billingInfo, setBillingInfo] = useState<BillingInfo | null>(null)
  const [upcomingInvoice, setUpcomingInvoice] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadBillingData()
  }, [])

  const loadBillingData = async () => {
    try {
      const [plansData, billingData, invoiceData] = await Promise.all([
        billingService.getPlans(),
        billingService.getBillingInfo(),
        billingService.getUpcomingInvoice().catch(() => null)
      ])

      setPlans(plansData)
      setBillingInfo(billingData)
      setUpcomingInvoice(invoiceData)
    } catch (error) {
      console.error('Failed to load billing data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleUpgrade = async (plan: Plan) => {
    if (!plan.stripe_price_id) return

    try {
      await billingService.redirectToCheckout(plan.stripe_price_id, 14) // 14-day trial
    } catch (error) {
      console.error('Failed to start checkout:', error)
    }
  }

  const handleManageBilling = async () => {
    try {
      await billingService.redirectToBillingPortal()
    } catch (error) {
      console.error('Failed to open billing portal:', error)
    }
  }

  const currentPlan = plans.find(p => p.id === billingInfo?.plan)
  const isSubscribed = billingInfo?.status === 'active' || billingInfo?.status === 'trialing'

  if (loading) {
    return (
      <div className="px-4 sm:px-6 lg:px-8">
        <div className="animate-pulse space-y-6">
          <div className="h-8 bg-gray-200 rounded w-1/4"></div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-96 bg-gray-200 rounded"></div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Billing & Subscription</h1>
        <p className="mt-1 text-sm text-gray-500">
          Manage your subscription and billing information.
        </p>
      </div>

      {/* Current Subscription */}
      {billingInfo && (
        <Card className="mb-8">
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <CreditCard className="h-5 w-5" />
              <span>Current Subscription</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center space-x-2">
                  <h3 className="text-lg font-semibold">{currentPlan?.name || 'Free'}</h3>
                  <Badge 
                    variant={isSubscribed ? 'default' : 'secondary'}
                    className="capitalize"
                  >
                    {billingInfo.status}
                  </Badge>
                </div>
                <p className="text-sm text-gray-500 mt-1">
                  {currentPlan?.description}
                </p>
                
                {billingInfo.subscription && (
                  <div className="mt-4 text-sm text-gray-600">
                    <p>
                      Next billing: {new Date(billingInfo.subscription.current_period_end * 1000).toLocaleDateString()}
                    </p>
                    {billingInfo.subscription.cancel_at_period_end && (
                      <p className="text-orange-600 flex items-center mt-1">
                        <AlertCircle className="h-4 w-4 mr-1" />
                        Subscription will cancel at period end
                      </p>
                    )}
                  </div>
                )}
              </div>
              
              <div className="text-right">
                <div className="text-2xl font-bold">
                  {currentPlan?.price === 0 ? 'Free' : billingService.formatPrice(currentPlan?.price || 0)}
                </div>
                {currentPlan && currentPlan.price > 0 && (
                  <div className="text-sm text-gray-500">per {currentPlan.billing_period}</div>
                )}
                
                {isSubscribed && (
                  <Button 
                    variant="outline" 
                    className="mt-3"
                    onClick={handleManageBilling}
                  >
                    Manage Billing
                  </Button>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Upcoming Invoice */}
      {upcomingInvoice && (
        <Card className="mb-8">
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <Calendar className="h-5 w-5" />
              <span>Upcoming Invoice</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">
                  Due: {new Date(upcomingInvoice.period_end * 1000).toLocaleDateString()}
                </p>
              </div>
              <div className="text-lg font-semibold">
                {billingService.formatPrice(upcomingInvoice.amount_due / 100, upcomingInvoice.currency.toUpperCase())}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Plans */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {plans.map((plan) => {
          const isCurrent = plan.id === billingInfo?.plan
          const isPopular = plan.id === 'pro'
          
          return (
            <Card 
              key={plan.id} 
              className={`relative ${isCurrent ? 'ring-2 ring-blue-500' : ''} ${isPopular ? 'border-blue-500' : ''}`}
            >
              {isPopular && (
                <div className="absolute -top-3 left-1/2 transform -translate-x-1/2">
                  <Badge className="bg-blue-600">Most Popular</Badge>
                </div>
              )}
              
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle>{plan.name}</CardTitle>
                  {isCurrent && <Badge variant="secondary">Current</Badge>}
                </div>
                <div className="mt-4">
                  <span className="text-4xl font-bold">
                    {plan.price === 0 ? 'Free' : billingService.formatPrice(plan.price)}
                  </span>
                  {plan.price > 0 && (
                    <span className="text-gray-500">/{plan.billing_period}</span>
                  )}
                </div>
                <CardDescription>{plan.description}</CardDescription>
              </CardHeader>
              
              <CardContent>
                <ul className="space-y-3 mb-6">
                  {plan.features.map((feature, index) => (
                    <li key={index} className="flex items-center space-x-2">
                      <Check className="h-4 w-4 text-green-500" />
                      <span className="text-sm">{feature}</span>
                    </li>
                  ))}
                </ul>
                
                <Separator className="mb-4" />
                
                {/* Usage Limits */}
                <div className="space-y-2 mb-6">
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center">
                      <FileText className="h-4 w-4 mr-1" />
                      Slides/month
                    </span>
                    <span>{plan.limits.slides_per_month === -1 ? 'Unlimited' : plan.limits.slides_per_month.toLocaleString()}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center">
                      <DollarSign className="h-4 w-4 mr-1" />
                      Exports/month
                    </span>
                    <span>{plan.limits.exports_per_month === -1 ? 'Unlimited' : plan.limits.exports_per_month.toLocaleString()}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center">
                      <Database className="h-4 w-4 mr-1" />
                      Storage
                    </span>
                    <span>
                      {plan.limits.storage_mb === -1 
                        ? 'Unlimited' 
                        : `${Math.round(plan.limits.storage_mb / 1024)}GB`}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center">
                      <Users className="h-4 w-4 mr-1" />
                      Collaborators
                    </span>
                    <span>{plan.limits.collaborators === -1 ? 'Unlimited' : plan.limits.collaborators}</span>
                  </div>
                </div>
                
                {isCurrent ? (
                  <Button className="w-full" disabled>
                    Current Plan
                  </Button>
                ) : plan.id === 'free' ? (
                  <Button 
                    variant="outline" 
                    className="w-full"
                    disabled={billingInfo?.plan === 'free'}
                  >
                    Downgrade to Free
                  </Button>
                ) : (
                  <Button 
                    className="w-full"
                    onClick={() => handleUpgrade(plan)}
                  >
                    {billingInfo?.plan === 'free' ? 'Start Free Trial' : 'Upgrade'}
                  </Button>
                )}
              </CardContent>
            </Card>
          )
        })}
      </div>
    </div>
  )
}