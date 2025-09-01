'use client'

import React, { useState, useEffect } from 'react'
import { useQuery } from 'react-query'
import { 
  Users, 
  Eye, 
  UserCheck, 
  Clock,
  Shield,
  Activity
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

interface CollaboratorActivity {
  id: string
  userId: string
  userName: string
  userAvatar?: string
  action: 'joined' | 'left' | 'edited' | 'commented' | 'viewed'
  details?: string
  timestamp: string
  slideIndex?: number
}

interface ActiveCollaborator {
  id: string
  name: string
  email: string
  avatar?: string
  isOnline: boolean
  lastSeen: string
  currentSlide?: number
  permissions: 'view' | 'comment' | 'edit' | 'admin'
  cursor?: { x: number; y: number; color: string }
}

interface CollaborationStatusProps {
  presentationId: string
  currentUser: {
    id: string
    name: string
    email: string
    avatar?: string
  }
}

export function CollaborationStatus({ presentationId, currentUser }: CollaborationStatusProps) {
  const [recentActivity, setRecentActivity] = useState<CollaboratorActivity[]>([])

  // Load active collaborators
  const { data: collaborators = [], isLoading } = useQuery(
    ['collaborators', presentationId],
    async () => {
      const response = await fetch(`/api/presentations/${presentationId}/collaborators`)
      if (!response.ok) {
        throw new Error('Failed to load collaborators')
      }
      return response.json()
    },
    {
      refetchInterval: 5000, // Refresh every 5 seconds
    }
  )

  // Load recent activity
  const { data: activities = [] } = useQuery(
    ['activity', presentationId],
    async () => {
      const response = await fetch(`/api/presentations/${presentationId}/activity`)
      if (!response.ok) {
        throw new Error('Failed to load activity')
      }
      return response.json()
    },
    {
      refetchInterval: 10000, // Refresh every 10 seconds
    }
  )

  useEffect(() => {
    setRecentActivity(activities)
  }, [activities])

  const getPermissionIcon = (permission: string) => {
    switch (permission) {
      case 'admin':
        return Shield
      case 'edit':
        return UserCheck
      case 'comment':
        return Users
      case 'view':
      default:
        return Eye
    }
  }

  const getPermissionColor = (permission: string) => {
    switch (permission) {
      case 'admin':
        return 'bg-purple-100 text-purple-600'
      case 'edit':
        return 'bg-green-100 text-green-600'
      case 'comment':
        return 'bg-blue-100 text-blue-600'
      case 'view':
      default:
        return 'bg-gray-100 text-gray-600'
    }
  }

  const getActivityIcon = (action: string) => {
    switch (action) {
      case 'joined':
        return '🟢'
      case 'left':
        return '🔴'
      case 'edited':
        return '✏️'
      case 'commented':
        return '💬'
      case 'viewed':
        return '👀'
      default:
        return '📝'
    }
  }

  const getActivityMessage = (activity: CollaboratorActivity) => {
    switch (activity.action) {
      case 'joined':
        return 'joined the presentation'
      case 'left':
        return 'left the presentation'
      case 'edited':
        return activity.slideIndex !== undefined 
          ? `edited slide ${activity.slideIndex + 1}` 
          : 'made changes'
      case 'commented':
        return activity.slideIndex !== undefined 
          ? `commented on slide ${activity.slideIndex + 1}` 
          : 'added a comment'
      case 'viewed':
        return 'viewed the presentation'
      default:
        return activity.details || 'performed an action'
    }
  }

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp)
    const now = new Date()
    const diffInMinutes = Math.floor((now.getTime() - date.getTime()) / (1000 * 60))

    if (diffInMinutes < 1) {
      return 'Just now'
    } else if (diffInMinutes < 60) {
      return `${diffInMinutes}m ago`
    } else if (diffInMinutes < 1440) {
      return `${Math.floor(diffInMinutes / 60)}h ago`
    } else {
      return date.toLocaleDateString()
    }
  }

  const onlineCollaborators = collaborators.filter((c: ActiveCollaborator) => c.isOnline)
  const offlineCollaborators = collaborators.filter((c: ActiveCollaborator) => !c.isOnline)

  return (
    <Card className="w-80">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center space-x-2">
          <Users className="h-5 w-5" />
          <span>Collaboration</span>
          {onlineCollaborators.length > 0 && (
            <Badge variant="secondary">
              {onlineCollaborators.length} online
            </Badge>
          )}
        </CardTitle>
      </CardHeader>

      <CardContent>
        <Tabs defaultValue="collaborators" className="space-y-4">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="collaborators">People</TabsTrigger>
            <TabsTrigger value="activity">Activity</TabsTrigger>
          </TabsList>

          {/* Collaborators Tab */}
          <TabsContent value="collaborators" className="space-y-4">
            {isLoading ? (
              <div className="text-center text-gray-500 py-4">Loading...</div>
            ) : (
              <ScrollArea className="h-64">
                <div className="space-y-3">
                  {/* Online Collaborators */}
                  {onlineCollaborators.length > 0 && (
                    <>
                      <div className="text-sm font-medium text-gray-700">
                        Online ({onlineCollaborators.length})
                      </div>
                      {onlineCollaborators.map((collaborator: ActiveCollaborator) => {
                        const PermissionIcon = getPermissionIcon(collaborator.permissions)
                        return (
                          <div key={collaborator.id} className="flex items-center space-x-3 p-2 rounded-lg hover:bg-gray-50">
                            <div className="relative">
                              <Avatar className="h-8 w-8">
                                <AvatarImage src={collaborator.avatar} />
                                <AvatarFallback>
                                  {collaborator.name.charAt(0).toUpperCase()}
                                </AvatarFallback>
                              </Avatar>
                              <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-green-500 rounded-full border-2 border-white"></div>
                            </div>
                            
                            <div className="flex-1 min-w-0">
                              <div className="flex items-center space-x-2">
                                <span className="text-sm font-medium truncate">
                                  {collaborator.name}
                                  {collaborator.id === currentUser.id && ' (You)'}
                                </span>
                                <div className={`p-1 rounded ${getPermissionColor(collaborator.permissions)}`}>
                                  <PermissionIcon className="h-3 w-3" />
                                </div>
                              </div>
                              {collaborator.currentSlide !== undefined && (
                                <div className="text-xs text-gray-500">
                                  On slide {collaborator.currentSlide + 1}
                                </div>
                              )}
                            </div>
                          </div>
                        )
                      })}
                    </>
                  )}

                  {/* Offline Collaborators */}
                  {offlineCollaborators.length > 0 && (
                    <>
                      {onlineCollaborators.length > 0 && (
                        <div className="border-t pt-3 mt-3" />
                      )}
                      <div className="text-sm font-medium text-gray-700">
                        Offline ({offlineCollaborators.length})
                      </div>
                      {offlineCollaborators.map((collaborator: ActiveCollaborator) => {
                        const PermissionIcon = getPermissionIcon(collaborator.permissions)
                        return (
                          <div key={collaborator.id} className="flex items-center space-x-3 p-2 rounded-lg opacity-60">
                            <div className="relative">
                              <Avatar className="h-8 w-8">
                                <AvatarImage src={collaborator.avatar} />
                                <AvatarFallback>
                                  {collaborator.name.charAt(0).toUpperCase()}
                                </AvatarFallback>
                              </Avatar>
                              <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-gray-400 rounded-full border-2 border-white"></div>
                            </div>
                            
                            <div className="flex-1 min-w-0">
                              <div className="flex items-center space-x-2">
                                <span className="text-sm font-medium truncate">
                                  {collaborator.name}
                                </span>
                                <div className={`p-1 rounded ${getPermissionColor(collaborator.permissions)}`}>
                                  <PermissionIcon className="h-3 w-3" />
                                </div>
                              </div>
                              <div className="text-xs text-gray-500">
                                Last seen {formatTime(collaborator.lastSeen)}
                              </div>
                            </div>
                          </div>
                        )
                      })}
                    </>
                  )}

                  {collaborators.length === 0 && (
                    <div className="text-center text-gray-500 py-8">
                      <Users className="h-12 w-12 mx-auto mb-2 text-gray-300" />
                      <p>No collaborators yet</p>
                      <p className="text-xs mt-1">Share this presentation to collaborate</p>
                    </div>
                  )}
                </div>
              </ScrollArea>
            )}
          </TabsContent>

          {/* Activity Tab */}
          <TabsContent value="activity" className="space-y-4">
            <ScrollArea className="h-64">
              {recentActivity.length === 0 ? (
                <div className="text-center text-gray-500 py-8">
                  <Activity className="h-12 w-12 mx-auto mb-2 text-gray-300" />
                  <p>No recent activity</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {recentActivity.map((activity) => (
                    <div key={activity.id} className="flex items-start space-x-3 p-2 rounded-lg hover:bg-gray-50">
                      <div className="text-lg">{getActivityIcon(activity.action)}</div>
                      <div className="flex-1 min-w-0">
                        <div className="text-sm">
                          <span className="font-medium">{activity.userName}</span>{' '}
                          <span className="text-gray-600">{getActivityMessage(activity)}</span>
                        </div>
                        <div className="flex items-center space-x-1 text-xs text-gray-500 mt-1">
                          <Clock className="h-3 w-3" />
                          <span>{formatTime(activity.timestamp)}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </ScrollArea>
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  )
}