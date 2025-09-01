'use client'

import { useState, useEffect, useRef, useCallback } from 'react'
import { io, Socket } from 'socket.io-client'
import { useSession } from 'next-auth/react'
import { tracking } from '@/lib/observability'

interface Collaborator {
  id: string
  name: string
  email: string
  color: string
  cursor?: { x: number; y: number }
  lastSeen: string
}

interface CollaborationState {
  isConnected: boolean
  collaborators: Collaborator[]
  cursors: Map<string, { x: number; y: number; color: string }>
  comments: any[]
}

export function useCollaboration(presentationId: string, readOnly: boolean = false) {
  const { data: session } = useSession()
  const [state, setState] = useState<CollaborationState>({
    isConnected: false,
    collaborators: [],
    cursors: new Map(),
    comments: []
  })
  
  const socketRef = useRef<Socket | null>(null)
  const cursorThrottleRef = useRef<NodeJS.Timeout>()

  // Initialize socket connection
  useEffect(() => {
    if (!session?.user || !presentationId) return

    const socket = io(process.env.NEXT_PUBLIC_WS_URL || 'http://localhost:8000', {
      path: '/ws/socket.io',
      transports: ['websocket', 'polling'],
      auth: {
        token: session.accessToken,
        presentationId,
        userId: session.user.id,
        userName: session.user.name,
        userEmail: session.user.email
      }
    })

    socketRef.current = socket

    // Connection events
    socket.on('connect', () => {
      setState(prev => ({ ...prev, isConnected: true }))
      tracking.trackUserAction('collaboration_connected', { presentation_id: presentationId })
      
      // Join presentation room
      socket.emit('join_presentation', { presentationId })
    })

    socket.on('disconnect', () => {
      setState(prev => ({ ...prev, isConnected: false, collaborators: [], cursors: new Map() }))
      tracking.trackUserAction('collaboration_disconnected', { presentation_id: presentationId })
    })

    socket.on('connect_error', (error) => {
      console.error('Socket connection error:', error)
      tracking.trackError(error, { presentation_id: presentationId })
    })

    // Collaboration events
    socket.on('user_joined', (data: { user: Collaborator }) => {
      setState(prev => ({
        ...prev,
        collaborators: [...prev.collaborators.filter(c => c.id !== data.user.id), data.user]
      }))
    })

    socket.on('user_left', (data: { userId: string }) => {
      setState(prev => {
        const newCursors = new Map(prev.cursors)
        newCursors.delete(data.userId)
        
        return {
          ...prev,
          collaborators: prev.collaborators.filter(c => c.id !== data.userId),
          cursors: newCursors
        }
      })
    })

    socket.on('cursor_moved', (data: { userId: string; x: number; y: number; color: string }) => {
      if (data.userId !== session.user.id) {
        setState(prev => {
          const newCursors = new Map(prev.cursors)
          newCursors.set(data.userId, { x: data.x, y: data.y, color: data.color })
          return { ...prev, cursors: newCursors }
        })
      }
    })

    socket.on('slide_updated', (data: { slideIndex: number; slideData: any; userId: string }) => {
      if (data.userId !== session.user.id) {
        // Handle incoming slide updates from other users
        // This would integrate with the slide editor hook
        console.log('Slide updated by another user:', data)
      }
    })

    socket.on('comment_added', (data: { comment: any }) => {
      setState(prev => ({
        ...prev,
        comments: [...prev.comments, data.comment]
      }))
    })

    socket.on('comment_updated', (data: { comment: any }) => {
      setState(prev => ({
        ...prev,
        comments: prev.comments.map(c => c.id === data.comment.id ? data.comment : c)
      }))
    })

    socket.on('comment_deleted', (data: { commentId: string }) => {
      setState(prev => ({
        ...prev,
        comments: prev.comments.filter(c => c.id !== data.commentId)
      }))
    })

    return () => {
      socket.disconnect()
      socketRef.current = null
    }
  }, [session, presentationId])

  // Send cursor position updates
  const updateCursor = useCallback((x: number, y: number) => {
    if (!socketRef.current || !session?.user || readOnly) return

    // Throttle cursor updates
    if (cursorThrottleRef.current) {
      clearTimeout(cursorThrottleRef.current)
    }

    cursorThrottleRef.current = setTimeout(() => {
      socketRef.current?.emit('cursor_move', {
        x,
        y,
        presentationId
      })
    }, 50) // Update every 50ms
  }, [session, presentationId, readOnly])

  // Send slide updates
  const broadcastSlideUpdate = useCallback((slideIndex: number, slideData: any) => {
    if (!socketRef.current || !session?.user || readOnly) return

    socketRef.current.emit('slide_update', {
      slideIndex,
      slideData,
      presentationId
    })
  }, [session, presentationId, readOnly])

  // Comment operations
  const addComment = useCallback(async (content: string, x: number, y: number, slideIndex: number) => {
    if (!session?.user) return

    const comment = {
      id: `comment_${Date.now()}`,
      content,
      x,
      y,
      slideIndex,
      authorId: session.user.id,
      authorName: session.user.name,
      createdAt: new Date().toISOString(),
      replies: []
    }

    try {
      const response = await fetch(`/api/presentations/${presentationId}/comments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(comment)
      })

      if (response.ok) {
        const savedComment = await response.json()
        socketRef.current?.emit('comment_add', { comment: savedComment, presentationId })
        
        tracking.trackUserAction('comment_added', {
          presentation_id: presentationId,
          slide_index: slideIndex
        })
      }
    } catch (error) {
      console.error('Failed to add comment:', error)
      tracking.trackError(error as Error, { presentation_id: presentationId })
    }
  }, [session, presentationId])

  const updateComment = useCallback(async (commentId: string, content: string) => {
    try {
      const response = await fetch(`/api/presentations/${presentationId}/comments/${commentId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content })
      })

      if (response.ok) {
        const updatedComment = await response.json()
        socketRef.current?.emit('comment_update', { comment: updatedComment, presentationId })
        
        tracking.trackUserAction('comment_updated', {
          presentation_id: presentationId,
          comment_id: commentId
        })
      }
    } catch (error) {
      console.error('Failed to update comment:', error)
      tracking.trackError(error as Error, { presentation_id: presentationId })
    }
  }, [presentationId])

  const deleteComment = useCallback(async (commentId: string) => {
    try {
      const response = await fetch(`/api/presentations/${presentationId}/comments/${commentId}`, {
        method: 'DELETE'
      })

      if (response.ok) {
        socketRef.current?.emit('comment_delete', { commentId, presentationId })
        
        tracking.trackUserAction('comment_deleted', {
          presentation_id: presentationId,
          comment_id: commentId
        })
      }
    } catch (error) {
      console.error('Failed to delete comment:', error)
      tracking.trackError(error as Error, { presentation_id: presentationId })
    }
  }, [presentationId])

  // Add reply to comment
  const addReply = useCallback(async (commentId: string, content: string) => {
    if (!session?.user) return

    const reply = {
      id: `reply_${Date.now()}`,
      content,
      authorId: session.user.id,
      authorName: session.user.name,
      createdAt: new Date().toISOString()
    }

    try {
      const response = await fetch(`/api/presentations/${presentationId}/comments/${commentId}/replies`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(reply)
      })

      if (response.ok) {
        const updatedComment = await response.json()
        socketRef.current?.emit('comment_update', { comment: updatedComment, presentationId })
        
        tracking.trackUserAction('comment_reply_added', {
          presentation_id: presentationId,
          comment_id: commentId
        })
      }
    } catch (error) {
      console.error('Failed to add reply:', error)
      tracking.trackError(error as Error, { presentation_id: presentationId })
    }
  }, [session, presentationId])

  // Clean up cursor throttle
  useEffect(() => {
    return () => {
      if (cursorThrottleRef.current) {
        clearTimeout(cursorThrottleRef.current)
      }
    }
  }, [])

  return {
    isConnected: state.isConnected,
    collaborators: state.collaborators,
    cursors: state.cursors,
    comments: state.comments,
    updateCursor,
    broadcastSlideUpdate,
    addComment,
    updateComment,
    deleteComment,
    addReply
  }
}