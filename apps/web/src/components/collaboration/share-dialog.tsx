'use client'

import React, { useState } from 'react'
import { useMutation, useQueryClient } from 'react-query'
import { 
  Share2, 
  Copy, 
  Mail, 
  Users, 
  Eye, 
  Edit, 
  Shield,
  X,
  Check,
  ExternalLink
} from 'lucide-react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue 
} from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { Badge } from '@/components/ui/badge'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { Separator } from '@/components/ui/separator'
import { toast } from 'react-hot-toast'
import { tracking } from '@/lib/observability'

interface ShareDialogProps {
  presentationId: string
  presentationTitle: string
  trigger?: React.ReactNode
}

interface ShareLink {
  id: string
  url: string
  permissions: 'view' | 'comment' | 'edit'
  expiresAt?: string
  isActive: boolean
  accessCount: number
  createdAt: string
}

interface UserPermission {
  id: string
  userId: string
  userEmail: string
  userName: string
  userAvatar?: string
  permissions: 'view' | 'comment' | 'edit' | 'admin'
  addedAt: string
  addedBy: string
}

const PERMISSION_LEVELS = [
  { value: 'view', label: 'Can view', icon: Eye, description: 'Can only view the presentation' },
  { value: 'comment', label: 'Can comment', icon: Users, description: 'Can view and add comments' },
  { value: 'edit', label: 'Can edit', icon: Edit, description: 'Can view, comment, and edit' },
  { value: 'admin', label: 'Admin', icon: Shield, description: 'Full access including sharing' }
]

export function ShareDialog({ presentationId, presentationTitle, trigger }: ShareDialogProps) {
  const queryClient = useQueryClient()
  const [open, setOpen] = useState(false)
  const [shareEmail, setShareEmail] = useState('')
  const [sharePermission, setSharePermission] = useState<string>('view')
  const [linkPermission, setLinkPermission] = useState<string>('view')
  const [linkExpiry, setLinkExpiry] = useState<string>('7d')
  const [requireAuth, setRequireAuth] = useState(true)
  const [copiedLink, setCopiedLink] = useState<string | null>(null)

  // Sample data - in real app this would come from API
  const [shareLinks] = useState<ShareLink[]>([
    {
      id: 'link1',
      url: `${window.location.origin}/presentations/${presentationId}/shared/abc123`,
      permissions: 'view',
      isActive: true,
      accessCount: 15,
      createdAt: new Date().toISOString()
    }
  ])

  const [userPermissions] = useState<UserPermission[]>([
    {
      id: 'perm1',
      userId: 'user1',
      userEmail: 'john@example.com',
      userName: 'John Smith',
      permissions: 'edit',
      addedAt: new Date().toISOString(),
      addedBy: 'current-user'
    },
    {
      id: 'perm2',
      userId: 'user2',
      userEmail: 'sarah@example.com',
      userName: 'Sarah Johnson',
      permissions: 'comment',
      addedAt: new Date().toISOString(),
      addedBy: 'current-user'
    }
  ])

  // Create share link mutation
  const createShareLinkMutation = useMutation(
    async (data: { permissions: string; expiresIn: string; requireAuth: boolean }) => {
      const response = await fetch(`/api/presentations/${presentationId}/share/links`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      })
      if (!response.ok) {
        throw new Error('Failed to create share link')
      }
      return response.json()
    },
    {
      onSuccess: (data) => {
        queryClient.invalidateQueries(['share-links', presentationId])
        copyToClipboard(data.url)
        tracking.trackUserAction('share_link_created', {
          presentation_id: presentationId,
          permissions: linkPermission,
          expires_in: linkExpiry,
          require_auth: requireAuth
        })
      }
    }
  )

  // Share with user mutation
  const shareWithUserMutation = useMutation(
    async (data: { email: string; permissions: string }) => {
      const response = await fetch(`/api/presentations/${presentationId}/share/users`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      })
      if (!response.ok) {
        throw new Error('Failed to share with user')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['user-permissions', presentationId])
        setShareEmail('')
        toast.success('Invitation sent successfully')
        tracking.trackUserAction('presentation_shared_with_user', {
          presentation_id: presentationId,
          permissions: sharePermission
        })
      }
    }
  )

  // Revoke access mutation
  const revokeAccessMutation = useMutation(
    async (permissionId: string) => {
      const response = await fetch(`/api/presentations/${presentationId}/share/users/${permissionId}`, {
        method: 'DELETE'
      })
      if (!response.ok) {
        throw new Error('Failed to revoke access')
      }
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['user-permissions', presentationId])
        tracking.trackUserAction('access_revoked', { presentation_id: presentationId })
      }
    }
  )

  const copyToClipboard = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedLink(text)
      toast.success('Link copied to clipboard')
      setTimeout(() => setCopiedLink(null), 2000)
    } catch (error) {
      toast.error('Failed to copy link')
    }
  }

  const handleCreateShareLink = () => {
    createShareLinkMutation.mutate({
      permissions: linkPermission,
      expiresIn: linkExpiry,
      requireAuth
    })
  }

  const handleShareWithUser = () => {
    if (!shareEmail.trim()) return
    
    shareWithUserMutation.mutate({
      email: shareEmail,
      permissions: sharePermission
    })
  }

  const getPermissionIcon = (permission: string) => {
    const perm = PERMISSION_LEVELS.find(p => p.value === permission)
    return perm?.icon || Eye
  }

  const getPermissionLabel = (permission: string) => {
    const perm = PERMISSION_LEVELS.find(p => p.value === permission)
    return perm?.label || 'Unknown'
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        {trigger || (
          <Button variant="outline">
            <Share2 className="h-4 w-4 mr-2" />
            Share
          </Button>
        )}
      </DialogTrigger>
      
      <DialogContent className="sm:max-w-[600px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Share "{presentationTitle}"</DialogTitle>
          <DialogDescription>
            Share this presentation with others or create a shareable link.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Share with specific users */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold">Share with people</h3>
            
            <div className="flex space-x-2">
              <Input
                placeholder="Enter email address"
                value={shareEmail}
                onChange={(e) => setShareEmail(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleShareWithUser()}
                className="flex-1"
              />
              <Select value={sharePermission} onValueChange={setSharePermission}>
                <SelectTrigger className="w-40">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {PERMISSION_LEVELS.filter(p => p.value !== 'admin').map((permission) => (
                    <SelectItem key={permission.value} value={permission.value}>
                      <div className="flex items-center space-x-2">
                        <permission.icon className="h-4 w-4" />
                        <span>{permission.label}</span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button 
                onClick={handleShareWithUser}
                disabled={!shareEmail.trim() || shareWithUserMutation.isLoading}
              >
                <Mail className="h-4 w-4 mr-1" />
                Invite
              </Button>
            </div>

            {/* Current user permissions */}
            {userPermissions.length > 0 && (
              <div className="space-y-3">
                <h4 className="font-medium">People with access</h4>
                {userPermissions.map((permission) => {
                  const Icon = getPermissionIcon(permission.permissions)
                  return (
                    <div key={permission.id} className="flex items-center justify-between p-3 border rounded-lg">
                      <div className="flex items-center space-x-3">
                        <Avatar className="h-10 w-10">
                          <AvatarImage src={permission.userAvatar} />
                          <AvatarFallback>
                            {permission.userName.charAt(0).toUpperCase()}
                          </AvatarFallback>
                        </Avatar>
                        <div>
                          <div className="font-medium">{permission.userName}</div>
                          <div className="text-sm text-gray-600">{permission.userEmail}</div>
                        </div>
                      </div>
                      
                      <div className="flex items-center space-x-2">
                        <Badge variant="outline" className="flex items-center space-x-1">
                          <Icon className="h-3 w-3" />
                          <span>{getPermissionLabel(permission.permissions)}</span>
                        </Badge>
                        
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => revokeAccessMutation.mutate(permission.id)}
                          className="text-red-600 hover:text-red-700"
                        >
                          <X className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          <Separator />

          {/* Share links */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold">Share with link</h3>
            
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Access level</Label>
                  <Select value={linkPermission} onValueChange={setLinkPermission}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {PERMISSION_LEVELS.filter(p => p.value !== 'admin').map((permission) => (
                        <SelectItem key={permission.value} value={permission.value}>
                          <div className="flex items-center space-x-2">
                            <permission.icon className="h-4 w-4" />
                            <span>{permission.label}</span>
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label>Expires in</Label>
                  <Select value={linkExpiry} onValueChange={setLinkExpiry}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="1d">1 day</SelectItem>
                      <SelectItem value="7d">7 days</SelectItem>
                      <SelectItem value="30d">30 days</SelectItem>
                      <SelectItem value="never">Never</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <Switch
                  id="requireAuth"
                  checked={requireAuth}
                  onCheckedChange={setRequireAuth}
                />
                <Label htmlFor="requireAuth">Require sign-in to access</Label>
              </div>

              <Button 
                onClick={handleCreateShareLink}
                disabled={createShareLinkMutation.isLoading}
                className="w-full"
              >
                {createShareLinkMutation.isLoading ? 'Creating...' : 'Create Share Link'}
              </Button>
            </div>

            {/* Existing share links */}
            {shareLinks.length > 0 && (
              <div className="space-y-3">
                <h4 className="font-medium">Active share links</h4>
                {shareLinks.map((link) => {
                  const Icon = getPermissionIcon(link.permissions)
                  return (
                    <div key={link.id} className="flex items-center justify-between p-3 border rounded-lg">
                      <div className="flex items-center space-x-3">
                        <div className="p-2 bg-blue-100 rounded-lg">
                          <Icon className="h-4 w-4 text-blue-600" />
                        </div>
                        <div>
                          <div className="flex items-center space-x-2">
                            <span className="font-medium">Share Link</span>
                            <Badge variant="outline">
                              {getPermissionLabel(link.permissions)}
                            </Badge>
                          </div>
                          <div className="text-sm text-gray-600">
                            {link.accessCount} views • Created {new Date(link.createdAt).toLocaleDateString()}
                          </div>
                        </div>
                      </div>
                      
                      <div className="flex items-center space-x-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => copyToClipboard(link.url)}
                        >
                          {copiedLink === link.url ? (
                            <Check className="h-4 w-4 text-green-600" />
                          ) : (
                            <Copy className="h-4 w-4" />
                          )}
                        </Button>
                        
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => window.open(link.url, '_blank')}
                        >
                          <ExternalLink className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}