'use client'

import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { 
  MessageCircle, 
  Reply, 
  MoreVertical, 
  Edit, 
  Trash2,
  Resolve,
  Plus,
  X
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { Textarea } from '@/components/ui/textarea'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useSession } from 'next-auth/react'
import { tracking } from '@/lib/observability'

interface Comment {
  id: string
  content: string
  x: number
  y: number
  slideIndex: number
  authorId: string
  authorName: string
  authorAvatar?: string
  isResolved: boolean
  createdAt: string
  updatedAt: string
  replies: CommentReply[]
}

interface CommentReply {
  id: string
  content: string
  authorId: string
  authorName: string
  authorAvatar?: string
  createdAt: string
}

interface CommentsSystemProps {
  presentationId: string
  slideIndex: number
  isReadOnly?: boolean
}

export function CommentsSystem({ 
  presentationId, 
  slideIndex, 
  isReadOnly = false 
}: CommentsSystemProps) {
  const { data: session } = useSession()
  const queryClient = useQueryClient()
  const [newCommentContent, setNewCommentContent] = useState('')
  const [showNewComment, setShowNewComment] = useState(false)
  const [newCommentPosition, setNewCommentPosition] = useState({ x: 0, y: 0 })
  const [editingComment, setEditingComment] = useState<string | null>(null)
  const [replyingTo, setReplyingTo] = useState<string | null>(null)
  const [replyContent, setReplyContent] = useState('')

  // Load comments for current slide
  const { data: comments = [], isLoading } = useQuery(
    ['comments', presentationId, slideIndex],
    async () => {
      const response = await fetch(`/api/presentations/${presentationId}/comments?slideIndex=${slideIndex}`)
      if (!response.ok) {
        throw new Error('Failed to load comments')
      }
      return response.json()
    },
    {
      enabled: !!presentationId
    }
  )

  // Add comment mutation
  const addCommentMutation = useMutation(
    async (data: { content: string; x: number; y: number; slideIndex: number }) => {
      const response = await fetch(`/api/presentations/${presentationId}/comments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      })
      if (!response.ok) {
        throw new Error('Failed to add comment')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['comments', presentationId, slideIndex])
        setNewCommentContent('')
        setShowNewComment(false)
      }
    }
  )

  // Update comment mutation
  const updateCommentMutation = useMutation(
    async ({ commentId, content }: { commentId: string; content: string }) => {
      const response = await fetch(`/api/presentations/${presentationId}/comments/${commentId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content })
      })
      if (!response.ok) {
        throw new Error('Failed to update comment')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['comments', presentationId, slideIndex])
        setEditingComment(null)
      }
    }
  )

  // Delete comment mutation
  const deleteCommentMutation = useMutation(
    async (commentId: string) => {
      const response = await fetch(`/api/presentations/${presentationId}/comments/${commentId}`, {
        method: 'DELETE'
      })
      if (!response.ok) {
        throw new Error('Failed to delete comment')
      }
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['comments', presentationId, slideIndex])
      }
    }
  )

  // Resolve comment mutation
  const resolveCommentMutation = useMutation(
    async ({ commentId, isResolved }: { commentId: string; isResolved: boolean }) => {
      const response = await fetch(`/api/presentations/${presentationId}/comments/${commentId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ isResolved })
      })
      if (!response.ok) {
        throw new Error('Failed to resolve comment')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['comments', presentationId, slideIndex])
      }
    }
  )

  // Add reply mutation
  const addReplyMutation = useMutation(
    async ({ commentId, content }: { commentId: string; content: string }) => {
      const response = await fetch(`/api/presentations/${presentationId}/comments/${commentId}/replies`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content })
      })
      if (!response.ok) {
        throw new Error('Failed to add reply')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['comments', presentationId, slideIndex])
        setReplyContent('')
        setReplyingTo(null)
      }
    }
  )

  const handleCanvasClick = (event: React.MouseEvent) => {
    if (isReadOnly) return

    const rect = event.currentTarget.getBoundingClientRect()
    const x = event.clientX - rect.left
    const y = event.clientY - rect.top

    setNewCommentPosition({ x, y })
    setShowNewComment(true)
  }

  const handleAddComment = () => {
    if (!newCommentContent.trim()) return

    addCommentMutation.mutate({
      content: newCommentContent,
      x: newCommentPosition.x,
      y: newCommentPosition.y,
      slideIndex
    })

    tracking.trackUserAction('comment_added', {
      presentation_id: presentationId,
      slide_index: slideIndex
    })
  }

  const handleUpdateComment = (commentId: string, content: string) => {
    updateCommentMutation.mutate({ commentId, content })
    tracking.trackUserAction('comment_updated', {
      comment_id: commentId,
      presentation_id: presentationId
    })
  }

  const handleDeleteComment = (commentId: string) => {
    if (confirm('Are you sure you want to delete this comment?')) {
      deleteCommentMutation.mutate(commentId)
      tracking.trackUserAction('comment_deleted', {
        comment_id: commentId,
        presentation_id: presentationId
      })
    }
  }

  const handleResolveComment = (commentId: string, isResolved: boolean) => {
    resolveCommentMutation.mutate({ commentId, isResolved })
    tracking.trackUserAction('comment_resolved', {
      comment_id: commentId,
      resolved: isResolved,
      presentation_id: presentationId
    })
  }

  const handleAddReply = (commentId: string) => {
    if (!replyContent.trim()) return

    addReplyMutation.mutate({ commentId, content: replyContent })
    tracking.trackUserAction('comment_reply_added', {
      comment_id: commentId,
      presentation_id: presentationId
    })
  }

  const CommentMarker = ({ comment }: { comment: Comment }) => (
    <div
      className={`absolute w-6 h-6 rounded-full flex items-center justify-center cursor-pointer z-10 ${
        comment.isResolved 
          ? 'bg-green-500 text-white' 
          : 'bg-blue-500 text-white animate-pulse'
      }`}
      style={{ 
        left: `${comment.x}px`, 
        top: `${comment.y}px`,
        transform: 'translate(-50%, -50%)'
      }}
      title={`Comment by ${comment.authorName}`}
    >
      <MessageCircle className="h-3 w-3" />
    </div>
  )

  const CommentCard = ({ comment }: { comment: Comment }) => (
    <Card className={`mb-4 ${comment.isResolved ? 'opacity-60' : ''}`}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex items-start space-x-3">
            <Avatar className="h-8 w-8">
              <AvatarImage src={comment.authorAvatar} />
              <AvatarFallback>
                {comment.authorName.charAt(0).toUpperCase()}
              </AvatarFallback>
            </Avatar>
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-medium text-sm">{comment.authorName}</span>
                {comment.isResolved && (
                  <Badge variant="secondary" className="text-xs">
                    Resolved
                  </Badge>
                )}
              </div>
              <span className="text-xs text-gray-500">
                {new Date(comment.createdAt).toLocaleString()}
              </span>
            </div>
          </div>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                <MoreVertical className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              {session?.user?.id === comment.authorId && !isReadOnly && (
                <>
                  <DropdownMenuItem onClick={() => setEditingComment(comment.id)}>
                    <Edit className="h-4 w-4 mr-2" />
                    Edit
                  </DropdownMenuItem>
                  <DropdownMenuItem 
                    onClick={() => handleDeleteComment(comment.id)}
                    className="text-red-600"
                  >
                    <Trash2 className="h-4 w-4 mr-2" />
                    Delete
                  </DropdownMenuItem>
                </>
              )}
              {!isReadOnly && (
                <DropdownMenuItem 
                  onClick={() => handleResolveComment(comment.id, !comment.isResolved)}
                >
                  <Resolve className="h-4 w-4 mr-2" />
                  {comment.isResolved ? 'Unresolve' : 'Resolve'}
                </DropdownMenuItem>
              )}
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {/* Comment Content */}
        {editingComment === comment.id ? (
          <div className="space-y-2">
            <Textarea
              defaultValue={comment.content}
              onBlur={(e) => {
                if (e.target.value !== comment.content) {
                  handleUpdateComment(comment.id, e.target.value)
                } else {
                  setEditingComment(null)
                }
              }}
              onKeyDown={(e) => {
                if (e.key === 'Escape') {
                  setEditingComment(null)
                }
              }}
              autoFocus
            />
            <div className="flex space-x-2">
              <Button 
                size="sm" 
                onClick={() => setEditingComment(null)}
              >
                Cancel
              </Button>
            </div>
          </div>
        ) : (
          <p className="text-sm whitespace-pre-wrap">{comment.content}</p>
        )}

        {/* Replies */}
        {comment.replies.length > 0 && (
          <div className="space-y-2 pl-4 border-l-2 border-gray-200">
            {comment.replies.map((reply) => (
              <div key={reply.id} className="flex items-start space-x-2">
                <Avatar className="h-6 w-6">
                  <AvatarImage src={reply.authorAvatar} />
                  <AvatarFallback className="text-xs">
                    {reply.authorName.charAt(0).toUpperCase()}
                  </AvatarFallback>
                </Avatar>
                <div className="flex-1">
                  <div className="flex items-center space-x-2">
                    <span className="text-xs font-medium">{reply.authorName}</span>
                    <span className="text-xs text-gray-500">
                      {new Date(reply.createdAt).toLocaleString()}
                    </span>
                  </div>
                  <p className="text-sm text-gray-700 mt-1">{reply.content}</p>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Reply Input */}
        {replyingTo === comment.id ? (
          <div className="space-y-2">
            <Textarea
              value={replyContent}
              onChange={(e) => setReplyContent(e.target.value)}
              placeholder="Add a reply..."
              rows={2}
            />
            <div className="flex space-x-2">
              <Button 
                size="sm" 
                onClick={() => handleAddReply(comment.id)}
                disabled={!replyContent.trim()}
              >
                Reply
              </Button>
              <Button 
                size="sm" 
                variant="outline"
                onClick={() => setReplyingTo(null)}
              >
                Cancel
              </Button>
            </div>
          </div>
        ) : (
          !isReadOnly && (
            <Button 
              size="sm" 
              variant="ghost"
              onClick={() => setReplyingTo(comment.id)}
              className="text-gray-600"
            >
              <Reply className="h-4 w-4 mr-1" />
              Reply
            </Button>
          )
        )}
      </CardContent>
    </Card>
  )

  return (
    <div className="relative h-full">
      {/* Canvas overlay for comment markers */}
      <div 
        className="absolute inset-0 pointer-events-none z-20"
        style={{ pointerEvents: showNewComment || isReadOnly ? 'none' : 'auto' }}
        onClick={handleCanvasClick}
      >
        {comments.map((comment) => (
          <CommentMarker key={comment.id} comment={comment} />
        ))}

        {/* New comment marker */}
        {showNewComment && (
          <div
            className="absolute w-6 h-6 bg-yellow-500 rounded-full flex items-center justify-center z-30"
            style={{ 
              left: `${newCommentPosition.x}px`, 
              top: `${newCommentPosition.y}px`,
              transform: 'translate(-50%, -50%)'
            }}
          >
            <Plus className="h-3 w-3 text-white" />
          </div>
        )}
      </div>

      {/* Comments sidebar */}
      <div className="absolute right-0 top-0 w-80 h-full bg-white border-l border-gray-200 z-30">
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="p-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold">
                Comments ({comments.filter(c => !c.isResolved).length})
              </h3>
              {!isReadOnly && (
                <Button 
                  size="sm"
                  onClick={() => setShowNewComment(true)}
                  disabled={showNewComment}
                >
                  <Plus className="h-4 w-4 mr-1" />
                  Add
                </Button>
              )}
            </div>
          </div>

          {/* Comments list */}
          <ScrollArea className="flex-1 p-4">
            {isLoading ? (
              <div className="text-center text-gray-500">Loading comments...</div>
            ) : comments.length === 0 ? (
              <div className="text-center text-gray-500 py-8">
                <MessageCircle className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                <p>No comments yet</p>
                {!isReadOnly && (
                  <p className="text-sm mt-2">Click on the slide to add a comment</p>
                )}
              </div>
            ) : (
              comments.map((comment) => (
                <CommentCard key={comment.id} comment={comment} />
              ))
            )}
          </ScrollArea>
        </div>
      </div>

      {/* New comment dialog */}
      {showNewComment && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <Card className="w-96">
            <CardHeader>
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-semibold">Add Comment</h3>
                <Button 
                  variant="ghost" 
                  size="sm"
                  onClick={() => setShowNewComment(false)}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <Textarea
                value={newCommentContent}
                onChange={(e) => setNewCommentContent(e.target.value)}
                placeholder="What would you like to comment on?"
                rows={3}
                autoFocus
              />
              <div className="flex space-x-2">
                <Button 
                  onClick={handleAddComment}
                  disabled={!newCommentContent.trim() || addCommentMutation.isLoading}
                >
                  {addCommentMutation.isLoading ? 'Adding...' : 'Add Comment'}
                </Button>
                <Button 
                  variant="outline"
                  onClick={() => setShowNewComment(false)}
                >
                  Cancel
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}