/**
 * Quick actions component for dashboard
 */
'use client'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { 
  Plus, 
  FileText, 
  Upload, 
  Palette, 
  Zap, 
  Users,
  ArrowRight
} from 'lucide-react'
import { useRouter } from 'next/navigation'

const quickActions = [
  {
    title: 'Create Presentation',
    description: 'Start with AI-powered generation',
    icon: Plus,
    color: 'bg-blue-500 hover:bg-blue-600',
    href: '/dashboard/presentations/new'
  },
  {
    title: 'Upload Document',
    description: 'Transform docs into slides',
    icon: Upload,
    color: 'bg-green-500 hover:bg-green-600',
    href: '/dashboard/upload'
  },
  {
    title: 'Browse Templates',
    description: 'Choose from pre-made designs',
    icon: FileText,
    color: 'bg-purple-500 hover:bg-purple-600',
    href: '/dashboard/templates'
  },
  {
    title: 'Create Brand Kit',
    description: 'Define your visual identity',
    icon: Palette,
    color: 'bg-orange-500 hover:bg-orange-600',
    href: '/dashboard/brand-kits/new'
  }
]

const featuredActions = [
  {
    title: 'AI Slide Generator',
    description: 'Generate slides from any topic with AI',
    icon: Zap,
    badge: 'AI-Powered'
  },
  {
    title: 'Team Collaboration',
    description: 'Invite team members and collaborate in real-time',
    icon: Users,
    badge: 'Pro Feature'
  }
]

export function QuickActions() {
  const router = useRouter()

  return (
    <Card>
      <CardHeader>
        <CardTitle>Quick Actions</CardTitle>
        <CardDescription>
          Get started with these common tasks
        </CardDescription>
      </CardHeader>
      <CardContent>
        {/* Primary Actions */}
        <div className="grid grid-cols-2 gap-3 mb-6">
          {quickActions.map((action) => (
            <Button
              key={action.title}
              variant="outline"
              className="h-auto p-4 flex flex-col items-start space-y-2 hover:bg-gray-50"
              onClick={() => router.push(action.href)}
            >
              <div className={`p-2 rounded-lg ${action.color}`}>
                <action.icon className="h-4 w-4 text-white" />
              </div>
              <div className="text-left">
                <div className="font-medium text-sm">{action.title}</div>
                <div className="text-xs text-gray-500">{action.description}</div>
              </div>
            </Button>
          ))}
        </div>

        {/* Featured Actions */}
        <div className="space-y-3">
          <h4 className="text-sm font-medium text-gray-900">Featured</h4>
          {featuredActions.map((action) => (
            <div 
              key={action.title}
              className="flex items-center justify-between p-3 rounded-lg border hover:bg-gray-50 cursor-pointer"
            >
              <div className="flex items-center space-x-3">
                <div className="p-2 rounded-lg bg-gray-100">
                  <action.icon className="h-4 w-4 text-gray-600" />
                </div>
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="text-sm font-medium">{action.title}</span>
                    <span className="px-2 py-1 text-xs bg-blue-100 text-blue-700 rounded-full">
                      {action.badge}
                    </span>
                  </div>
                  <p className="text-xs text-gray-500">{action.description}</p>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 text-gray-400" />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}