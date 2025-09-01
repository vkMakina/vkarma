/**
 * React hook for collaboration features
 */
'use client'

import { useEffect, useRef, useState } from 'react'
import { useSession } from 'next-auth/react'
import collaborationService, { CollaborationEvents } from '@/services/collaboration'

interface Collaborator {
  user_id: string
  user_name: string
  user_avatar?: string
  cursor_position?: {
    user_id: string
    user_name: string
    position: { x: number; y: number }
    slide_id: string
  }
}

interface UseCollaborationOptions {
  deckId?: string
  slideId?: string
  autoJoin?: boolean
}

export function useCollaboration(options: UseCollaborationOptions = {}) {
  const { data: session } = useSession()
  const { deckId, slideId, autoJoin = true } = options
  
  const [isConnected, setIsConnected] = useState(false)
  const [collaborators, setCollaborators] = useState<Collaborator[]>([])
  const [cursors, setCursors] = useState<Map<string, any>>(new Map())
  const [comments, setComments] = useState<any[]>([])
  const [typingUsers, setTypingUsers] = useState<Set<string>>(new Set())
  const [currentDeck, setCurrentDeck] = useState<string | null>(null)
  
  const listenersRef = useRef<Map<string, Function>>(new Map())

  // Connection status
  useEffect(() => {
    const updateConnectionStatus = () => {
      setIsConnected(collaborationService.isConnected())
    }

    const connectedListener = () => updateConnectionStatus()
    const disconnectedListener = () => updateConnectionStatus()

    collaborationService.on('connected', connectedListener)
    collaborationService.on('error', disconnectedListener)

    // Initial status
    updateConnectionStatus()

    return () => {
      collaborationService.off('connected', connectedListener)
      collaborationService.off('error', disconnectedListener)
    }
  }, [])

  // Auto-join deck
  useEffect(() => {
    if (session && deckId && autoJoin && isConnected) {
      joinDeck(deckId)
    }

    return () => {
      if (deckId) {
        leaveDeck(deckId)
      }
    }
  }, [session, deckId, autoJoin, isConnected])

  // Set up event listeners
  useEffect(() => {
    const setupListener = <K extends keyof CollaborationEvents>(
      event: K,
      handler: CollaborationEvents[K]
    ) => {
      collaborationService.on(event, handler)
      listenersRef.current.set(event, handler as Function)
    }

    // Deck events
    setupListener('deck_joined', (data) => {
      setCurrentDeck(data.deck_id)
      setCollaborators(data.collaborators || [])
    })

    setupListener('deck_left', (data) => {
      if (data.deck_id === currentDeck) {
        setCurrentDeck(null)
        setCollaborators([])
        setCursors(new Map())
        setComments([])
        setTypingUsers(new Set())
      }
    })

    setupListener('collaborator_joined', (data) => {
      setCollaborators(prev => [
        ...prev.filter(c => c.user_id !== data.user_id),
        {
          user_id: data.user_id,
          user_name: data.user_name,
          user_avatar: data.user_avatar
        }
      ])
    })

    setupListener('collaborator_left', (data) => {
      setCollaborators(prev => prev.filter(c => c.user_id !== data.user_id))
      setCursors(prev => {
        const newCursors = new Map(prev)
        newCursors.delete(data.user_id)
        return newCursors
      })
      setTypingUsers(prev => {
        const newTyping = new Set(prev)
        newTyping.delete(data.user_id)
        return newTyping
      })
    })

    // Cursor events
    setupListener('cursor_moved', (data) => {
      setCursors(prev => {
        const newCursors = new Map(prev)
        newCursors.set(data.user_id, data)
        return newCursors
      })
    })

    // Comment events
    setupListener('comment_added', (data) => {
      setComments(prev => [...prev, data])
    })

    // Typing events
    setupListener('user_typing', (data) => {
      if (data.slide_id === slideId) {
        setTypingUsers(prev => new Set([...prev, data.user_id]))
      }
    })

    setupListener('user_stopped_typing', (data) => {
      if (data.slide_id === slideId) {
        setTypingUsers(prev => {
          const newTyping = new Set(prev)
          newTyping.delete(data.user_id)
          return newTyping
        })
      }
    })

    return () => {
      // Clean up listeners
      listenersRef.current.forEach((handler, event) => {
        collaborationService.off(event as keyof CollaborationEvents, handler)
      })
      listenersRef.current.clear()
    }
  }, [currentDeck, slideId])

  // Methods
  const joinDeck = async (deckId: string) => {
    await collaborationService.joinDeck(deckId)
  }

  const leaveDeck = async (deckId: string) => {
    await collaborationService.leaveDeck(deckId)
  }

  const sendSlideUpdate = (slideId: string, changes: any) => {
    collaborationService.sendSlideUpdate(slideId, changes)
  }

  const sendCursorMove = (position: { x: number; y: number }) => {
    if (slideId) {
      collaborationService.sendCursorMove(slideId, position)
    }
  }

  const addComment = (comment: string, position?: { x: number; y: number }) => {
    if (slideId) {
      collaborationService.addComment(slideId, comment, position)
    }
  }

  const startTyping = (elementId?: string) => {
    if (slideId) {
      collaborationService.startTyping(slideId, elementId)
    }
  }

  const stopTyping = (elementId?: string) => {
    if (slideId) {
      collaborationService.stopTyping(slideId, elementId)
    }
  }

  // Get cursors for current slide
  const getCurrentSlideCursors = () => {
    if (!slideId) return []
    
    return Array.from(cursors.values()).filter(
      cursor => cursor.slide_id === slideId
    )
  }

  // Get comments for current slide
  const getCurrentSlideComments = () => {
    if (!slideId) return []
    
    return comments.filter(comment => comment.slide_id === slideId)
  }

  return {
    // State
    isConnected,
    collaborators,
    cursors: getCurrentSlideCursors(),
    comments: getCurrentSlideComments(),
    typingUsers: Array.from(typingUsers),
    currentDeck,
    
    // Methods
    joinDeck,
    leaveDeck,
    sendSlideUpdate,
    sendCursorMove,
    addComment,
    startTyping,
    stopTyping,
    
    // Service reference for advanced usage
    service: collaborationService
  }
}