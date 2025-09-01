/**
 * Recent activity feed component
 */
'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { FileText, Users, Share, Download, Edit } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

interface Activity {
  id: string
  type: 'created' | 'edited' | 'shared' | 'exported' | 'collaborated'
  description: string
  user: {
    name: string
    avatar?: string
  }
  timestamp: string
  metadata?: {
    projectName?: string
    deckName?: string
    collaboratorCount?: number
  }
}

const mockActivities: Activity[] = [
  {
    id: '1',
    type: 'created',
    description: 'Created new presentation "Q4 Marketing Strategy"',
    user: { name: 'John Doe', avatar: '/avatars/john.jpg' },
    timestamp: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
    metadata: { projectName: 'Marketing Campaign' }
  },
  {
    id: '2',
    type: 'collaborated',
    description: 'Invited 3 team members to "Product Launch Deck"',
    user: { name: 'Sarah Wilson', avatar: '/avatars/sarah.jpg' },
    timestamp: new Date(Date.now() - 4 * 60 * 60 * 1000).toISOString(),
    metadata: { collaboratorCount: 3 }
  },
  {
    id: '3',
    type: 'exported',
    description: 'Exported "Sales Presentation" to PowerPoint',
    user: { name: 'Mike Chen', avatar: '/avatars/mike.jpg' },
    timestamp: new Date(Date.now() - 6 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: '4',
    type: 'edited',
    description: 'Updated slides in "Company Overview"',
    user: { name: 'Emily Davis', avatar: '/avatars/emily.jpg' },
    timestamp: new Date(Date.now() - 8 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: '5',
    type: 'shared',
    description: 'Shared "Budget Review" with external stakeholders',
    user: { name: 'Alex Johnson', avatar: '/avatars/alex.jpg' },
    timestamp: new Date(Date.now() - 12 * 60 * 60 * 1000).toISOString(),
  }
]

const activityIcons = {
  created: FileText,
  edited: Edit,
  shared: Share,
  exported: Download,
  collaborated: Users,
}

const activityColors = {
  created: 'bg-green-100 text-green-600',
  edited: 'bg-blue-100 text-blue-600',
  shared: 'bg-purple-100 text-purple-600',
  exported: 'bg-orange-100 text-orange-600',
  collaborated: 'bg-pink-100 text-pink-600',
}

export function RecentActivity() {
  const [activities, setActivities] = useState<Activity[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Simulate API call
    setTimeout(() => {
      setActivities(mockActivities)
      setLoading(false)
    }, 1000)
  }, [])

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Recent Activity</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="flex items-center space-x-3 animate-pulse">
                <div className="h-8 w-8 rounded-full bg-gray-200"></div>
                <div className="flex-1 space-y-1">
                  <div className="h-3 bg-gray-200 rounded w-3/4"></div>
                  <div className="h-2 bg-gray-200 rounded w-1/2"></div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Recent Activity</CardTitle>
        <CardDescription>
          What's been happening in your organization
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {activities.map((activity) => {
            const Icon = activityIcons[activity.type]
            
            return (
              <div key={activity.id} className="flex items-start space-x-3">
                <div className={`flex h-8 w-8 items-center justify-center rounded-full ${activityColors[activity.type]}`}>
                  <Icon className="h-4 w-4" />
                </div>
                
                <div className="flex-1 min-w-0">
                  <div className="flex items-center space-x-2">
                    <p className="text-sm text-gray-900 truncate">
                      {activity.description}
                    </p>
                  </div>
                  
                  <div className="flex items-center space-x-2 mt-1">
                    <Avatar className="h-5 w-5">
                      <AvatarImage src={activity.user.avatar} />
                      <AvatarFallback className="text-xs">
                        {activity.user.name.split(' ').map(n => n[0]).join('')}
                      </AvatarFallback>
                    </Avatar>
                    <span className="text-xs text-gray-500">
                      {activity.user.name}
                    </span>
                    <span className="text-xs text-gray-400">•</span>
                    <span className="text-xs text-gray-500">
                      {formatDistanceToNow(new Date(activity.timestamp), { addSuffix: true })}
                    </span>
                  </div>
                  
                  {activity.metadata && (
                    <div className="mt-2">
                      {activity.metadata.projectName && (
                        <Badge variant="outline" className="text-xs">
                          {activity.metadata.projectName}
                        </Badge>
                      )}
                      {activity.metadata.collaboratorCount && (
                        <Badge variant="outline" className="text-xs">
                          {activity.metadata.collaboratorCount} collaborators
                        </Badge>
                      )}
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
        
        <div className="mt-6 text-center">
          <button className="text-sm text-blue-600 hover:text-blue-500">
            View all activity
          </button>
        </div>
      </CardContent>
    </Card>
  )
}