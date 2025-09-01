/**
 * Billing success page after Stripe checkout
 */
'use client'

import { useEffect, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { CheckCircle, ArrowRight } from 'lucide-react'

export default function BillingSuccessPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [sessionId] = useState(searchParams.get('session_id'))

  useEffect(() => {
    // You could verify the session with Stripe here
    // stripe.checkout.sessions.retrieve(sessionId)
  }, [sessionId])

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="flex justify-center mb-4">
            <CheckCircle className="h-16 w-16 text-green-500" />
          </div>
          <CardTitle className="text-2xl">Payment Successful!</CardTitle>
          <CardDescription>
            Your subscription has been activated successfully.
          </CardDescription>
        </CardHeader>
        <CardContent className="text-center space-y-4">
          <p className="text-sm text-gray-600">
            You now have access to all premium features. Start creating amazing presentations!
          </p>
          
          <div className="space-y-2">
            <Button 
              className="w-full"
              onClick={() => router.push('/dashboard')}
            >
              Go to Dashboard
              <ArrowRight className="h-4 w-4 ml-2" />
            </Button>
            
            <Button 
              variant="outline"
              className="w-full"
              onClick={() => router.push('/dashboard/billing')}
            >
              View Billing Details
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}