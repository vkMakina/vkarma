/**
 * Collaboration components for real-time features
 */
'use client'

import { useState } from 'react'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { useCollaboration } from '@/hooks/useCollaboration'
import { MessageCircle, Users, Wifi, WifiOff } from 'lucide-react'

interface CollaborationPanelProps {
  deckId: string
  slideId?: string
}

export function CollaborationPanel({ deckId, slideId }: CollaborationPanelProps) {
  const {
    isConnected,
    collaborators,
    cursors,
    comments,
    typingUsers,
    addComment,
    startTyping,
    stopTyping
  } = useCollaboration({ deckId, slideId })

  const [newComment, setNewComment] = useState('')

  const handleAddComment = () => {
    if (newComment.trim()) {
      addComment(newComment.trim())
      setNewComment('')
    }
  }

  return (
    <div className="w-80 h-full border-l bg-white flex flex-col">
      {/* Header */}
      <div className="p-4 border-b">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-gray-900">Collaboration</h3>
          <div className="flex items-center space-x-2">
            {isConnected ? (
              <div className="flex items-center text-green-600">
                <Wifi className="h-4 w-4 mr-1" />
                <span className="text-xs">Live</span>
              </div>
            ) : (
              <div className="flex items-center text-red-600">
                <WifiOff className="h-4 w-4 mr-1" />
                <span className="text-xs">Offline</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Collaborators */}
      <div className="p-4 border-b">
        <div className="flex items-center space-x-2 mb-3">
          <Users className="h-4 w-4 text-gray-500" />
          <span className="text-sm font-medium text-gray-700">
            Active ({collaborators.length})
          </span>
        </div>
        
        <div className="space-y-2">
          {collaborators.map((collaborator) => (
            <div key={collaborator.user_id} className="flex items-center space-x-2">
              <Avatar className="h-6 w-6">
                <AvatarImage src={collaborator.user_avatar} />
                <AvatarFallback className="text-xs">
                  {collaborator.user_name.split(' ').map(n => n[0]).join('')}
                </AvatarFallback>
              </Avatar>
              <span className="text-sm text-gray-700">{collaborator.user_name}</span>
              {typingUsers.includes(collaborator.user_id) && (
                <Badge variant="secondary" className="text-xs">
                  typing...
                </Badge>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Comments */}
      <div className="flex-1 flex flex-col">
        <div className="p-4 border-b">
          <div className="flex items-center space-x-2 mb-3">
            <MessageCircle className="h-4 w-4 text-gray-500" />
            <span className="text-sm font-medium text-gray-700">
              Comments ({comments.length})
            </span>
          </div>
        </div>

        {/* Comments List */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {comments.map((comment, index) => (
            <div key={index} className="flex space-x-2">
              <Avatar className="h-6 w-6 flex-shrink-0">
                <AvatarImage src={comment.user_avatar} />
                <AvatarFallback className="text-xs">
                  {comment.user_name.split(' ').map((n: string) => n[0]).join('')}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 min-w-0">
                <div className="flex items-center space-x-1">
                  <span className="text-xs font-medium text-gray-900">
                    {comment.user_name}
                  </span>
                  <span className="text-xs text-gray-500">
                    {new Date(comment.timestamp * 1000).toLocaleTimeString()}
                  </span>
                </div>
                <p className="text-sm text-gray-700 mt-1">{comment.comment}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Add Comment */}
        <div className="p-4 border-t">
          <div className="flex space-x-2">
            <Input
              placeholder="Add a comment..."
              value={newComment}
              onChange={(e) => setNewComment(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  handleAddComment()
                } else {
                  startTyping()
                }
              }}
              onBlur={() => stopTyping()}
              className="flex-1"
            />
            <Button 
              size="sm" 
              onClick={handleAddComment}
              disabled={!newComment.trim()}
            >
              Send
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}

interface CollaboratorCursorsProps {
  cursors: any[]
}

export function CollaboratorCursors({ cursors }: CollaboratorCursorsProps) {
  return (
    <>
      {cursors.map((cursor) => (
        <div
          key={cursor.user_id}
          className="absolute pointer-events-none z-50"
          style={{
            left: cursor.position.x,
            top: cursor.position.y,
            transform: 'translate(-50%, -50%)'
          }}
        >
          {/* Cursor pointer */}
          <div className="relative">
            <svg width="20" height="20" viewBox="0 0 20 20">
              <path
                d="M0 0l7.5 10L5 10l-1.25 5L0 0z"
                fill={`hsl(${cursor.user_id.slice(-6)}, 70%, 50%)`}
                stroke="white"
                strokeWidth="1"
              />
            </svg>
            
            {/* User name label */}
            <div 
              className="absolute top-5 left-0 px-2 py-1 text-xs text-white rounded shadow-lg whitespace-nowrap"
              style={{
                backgroundColor: `hsl(${cursor.user_id.slice(-6)}, 70%, 50%)`
              }}
            >
              {cursor.user_name}
            </div>
          </div>
        </div>
      ))}
    </>
  )
}

interface PresenceIndicatorProps {
  isConnected: boolean
  collaboratorCount: number
}

export function PresenceIndicator({ isConnected, collaboratorCount }: PresenceIndicatorProps) {
  return (
    <div className="flex items-center space-x-2">
      <div className={`h-2 w-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
      <span className="text-sm text-gray-600">
        {collaboratorCount > 0 ? `${collaboratorCount} active` : 'No collaborators'}
      </span>
    </div>
  )
}