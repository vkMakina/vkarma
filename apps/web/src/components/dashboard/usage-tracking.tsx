/**
 * Usage tracking dashboard component
 */
'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { 
  BarChart3, 
  Database, 
  FileText, 
  Download, 
  Zap, 
  Users, 
  Palette,
  TrendingUp,
  AlertTriangle,
  CheckCircle
} from 'lucide-react'
import usageTrackingService, { UsageSummary } from '@/services/usage-tracking'
import { useRouter } from 'next/navigation'

const usageTypeIcons = {
  slides_created: FileText,
  exports_generated: Download,
  storage_used: Database,
  ai_requests: Zap,
  collaborators_invited: Users,
  templates_created: Palette,
  dynamic_elements: BarChart3
}

const usageTypeNames = {
  slides_created: 'Slides Created',
  exports_generated: 'Exports Generated',
  storage_used: 'Storage Used',
  ai_requests: 'AI Requests',
  collaborators_invited: 'Collaborators',
  templates_created: 'Templates Created',
  dynamic_elements: 'Dynamic Elements'
}

export function UsageTrackingDashboard() {
  const router = useRouter()
  const [usageSummary, setUsageSummary] = useState<UsageSummary | null>(null)
  const [analytics, setAnalytics] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadUsageData()
  }, [])

  const loadUsageData = async () => {
    try {
      const [summaryData, analyticsData] = await Promise.all([
        usageTrackingService.getUsageSummary(),
        usageTrackingService.getUsageAnalytics()
      ])

      setUsageSummary(summaryData)
      setAnalytics(analyticsData)
    } catch (error) {
      console.error('Failed to load usage data:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="h-32 bg-gray-200 rounded"></div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (!usageSummary) {
    return (
      <div className="text-center py-8">
        <p className="text-gray-500">Failed to load usage data</p>
        <Button onClick={loadUsageData} className="mt-4">
          Retry
        </Button>
      </div>
    )
  }

  const nearLimits = analytics?.analytics?.near_limits || []
  const recommendations = analytics?.analytics?.recommendations || []

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Usage & Quotas</h2>
          <p className="text-sm text-gray-500">
            Monitor your current usage and plan limits
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <Badge variant="outline" className="capitalize">
            {usageSummary.plan} Plan
          </Badge>
          <Button 
            variant="outline" 
            size="sm"
            onClick={() => router.push('/dashboard/billing')}
          >
            Manage Plan
          </Button>
        </div>
      </div>

      {/* Alerts */}
      {nearLimits.length > 0 && (
        <Card className="border-orange-200 bg-orange-50">
          <CardHeader>
            <CardTitle className="flex items-center text-orange-800">
              <AlertTriangle className="h-5 w-5 mr-2" />
              Approaching Limits
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {nearLimits.map((item: any, index: number) => (
                <div key={index} className="flex items-center justify-between text-sm">
                  <span className="text-orange-700">
                    {usageTypeNames[item.type as keyof typeof usageTypeNames] || item.type}
                  </span>
                  <span className="font-medium text-orange-800">
                    {item.current.toLocaleString()} / {item.limit.toLocaleString()} ({Math.round(item.percentage)}%)
                  </span>
                </div>
              ))}
            </div>
            {recommendations.length > 0 && (
              <div className="mt-4 pt-4 border-t border-orange-200">
                <p className="text-sm text-orange-700">
                  💡 {recommendations[0].message}
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Usage Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {Object.entries(usageSummary.usage).map(([usageType, data]) => {
          const Icon = usageTypeIcons[usageType as keyof typeof usageTypeIcons] || BarChart3
          const name = usageTypeNames[usageType as keyof typeof usageTypeNames] || usageType
          
          return (
            <Card key={usageType}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">{name}</CardTitle>
                <Icon className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-2xl font-bold">
                      {usageTrackingService.formatNumber(data.current)}
                    </span>
                    {!data.unlimited && (
                      <span 
                        className={`text-sm font-medium ${usageTrackingService.getUsageColor(data.percentage)}`}
                      >
                        {Math.round(data.percentage)}%
                      </span>
                    )}
                  </div>
                  
                  {!data.unlimited && (
                    <div className="space-y-1">
                      <Progress 
                        value={data.percentage} 
                        className="h-2"
                      />
                      <div className="flex justify-between text-xs text-gray-500">
                        <span>
                          {usageTrackingService.formatNumber(data.remaining)} remaining
                        </span>
                        <span>
                          Limit: {usageTrackingService.formatNumber(data.limit)}
                        </span>
                      </div>
                    </div>
                  )}
                  
                  {data.unlimited && (
                    <div className="flex items-center text-sm text-green-600">
                      <CheckCircle className="h-4 w-4 mr-1" />
                      Unlimited
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          )
        })}
      </div>

      {/* Analytics Summary */}
      {analytics && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center">
              <TrendingUp className="h-5 w-5 mr-2" />
              Usage Analytics
            </CardTitle>
            <CardDescription>
              Overview of your usage patterns and recommendations
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="text-center">
                <div className="text-2xl font-bold text-gray-900">
                  {Math.round(analytics.analytics.total_usage_percentage)}%
                </div>
                <div className="text-sm text-gray-500">Average Usage</div>
              </div>
              
              <div className="text-center">
                <div className="text-2xl font-bold text-orange-600">
                  {nearLimits.length}
                </div>
                <div className="text-sm text-gray-500">Near Limits</div>
              </div>
              
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-600">
                  {recommendations.length}
                </div>
                <div className="text-sm text-gray-500">Recommendations</div>
              </div>
            </div>
            
            {recommendations.length > 0 && (
              <div className="mt-6 pt-6 border-t">
                <h4 className="font-medium text-gray-900 mb-3">Recommendations</h4>
                <div className="space-y-2">
                  {recommendations.map((rec: any, index: number) => (
                    <div key={index} className="flex items-start space-x-2">
                      <div className={`w-2 h-2 rounded-full mt-2 ${
                        rec.priority === 'high' ? 'bg-red-500' : 
                        rec.priority === 'medium' ? 'bg-yellow-500' : 'bg-blue-500'
                      }`} />
                      <div className="flex-1">
                        <p className="text-sm text-gray-700">{rec.message}</p>
                        {rec.type === 'upgrade_plan' && (
                          <Button 
                            size="sm" 
                            className="mt-2"
                            onClick={() => router.push('/dashboard/billing')}
                          >
                            Upgrade Plan
                          </Button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  )
}