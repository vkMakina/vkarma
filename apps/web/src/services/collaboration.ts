/**
 * Socket.IO client service for real-time collaboration
 */
import { io, Socket } from 'socket.io-client'
import { getSession } from 'next-auth/react'

export interface CollaborationEvents {
  // Connection events
  connected: (data: { status: string }) => void
  error: (data: { message: string }) => void
  
  // Deck collaboration events
  deck_joined: (data: { deck_id: string; collaborators: any[] }) => void
  deck_left: (data: { deck_id: string }) => void
  collaborator_joined: (data: { user_id: string; user_name: string; user_avatar?: string }) => void
  collaborator_left: (data: { user_id: string; user_name: string }) => void
  
  // Content updates
  slide_updated: (data: { 
    deck_id: string
    slide_id: string
    changes: any
    user_id: string
    user_name: string
    timestamp: number
  }) => void
  
  // Cursor and presence
  cursor_moved: (data: {
    user_id: string
    user_name: string
    position: { x: number; y: number }
    slide_id: string
  }) => void
  
  // Comments
  comment_added: (data: {
    deck_id: string
    slide_id: string
    comment: string
    position?: { x: number; y: number }
    user_id: string
    user_name: string
    user_avatar?: string
    timestamp: number
  }) => void
  
  // Typing indicators
  user_typing: (data: {
    user_id: string
    user_name: string
    slide_id: string
    element_id?: string
  }) => void
  
  user_stopped_typing: (data: {
    user_id: string
    slide_id: string
    element_id?: string
  }) => void
  
  // General updates
  deck_update: (data: {
    type: string
    data: any
    timestamp: number
  }) => void
  
  notification: (data: {
    type: string
    data: any
    timestamp: number
  }) => void
}

class CollaborationService {
  private socket: Socket | null = null
  private currentDeck: string | null = null
  private eventListeners: Map<string, Function[]> = new Map()
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private isConnecting = false

  constructor() {
    this.connect()
  }

  async connect() {
    if (this.socket?.connected || this.isConnecting) {
      return
    }

    this.isConnecting = true

    try {
      // Get authentication token
      const session = await getSession()
      if (!session?.accessToken) {
        console.warn('No access token available for Socket.IO connection')
        return
      }

      // Create socket connection
      this.socket = io(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', {
        path: '/socket.io/',
        auth: {
          token: session.accessToken
        },
        transports: ['websocket', 'polling'],
        reconnection: true,
        reconnectionAttempts: this.maxReconnectAttempts,
        reconnectionDelay: 1000,
        timeout: 20000
      })

      this.setupEventHandlers()
      this.isConnecting = false

    } catch (error) {
      console.error('Failed to connect to Socket.IO:', error)
      this.isConnecting = false
    }
  }

  private setupEventHandlers() {
    if (!this.socket) return

    // Connection events
    this.socket.on('connect', () => {
      console.log('Connected to collaboration service')
      this.reconnectAttempts = 0
    })

    this.socket.on('disconnect', (reason) => {
      console.log('Disconnected from collaboration service:', reason)
    })

    this.socket.on('connect_error', (error) => {
      console.error('Connection error:', error)
      this.reconnectAttempts++
      
      if (this.reconnectAttempts >= this.maxReconnectAttempts) {
        console.error('Max reconnection attempts reached')
      }
    })

    // Forward all collaboration events to registered listeners
    const eventTypes: (keyof CollaborationEvents)[] = [
      'connected', 'error', 'deck_joined', 'deck_left', 'collaborator_joined',
      'collaborator_left', 'slide_updated', 'cursor_moved', 'comment_added',
      'user_typing', 'user_stopped_typing', 'deck_update', 'notification'
    ]

    eventTypes.forEach(eventType => {
      this.socket?.on(eventType, (data: any) => {
        this.emit(eventType, data)
      })
    })
  }

  // Event handling
  on<K extends keyof CollaborationEvents>(
    event: K,
    listener: CollaborationEvents[K]
  ) {
    if (!this.eventListeners.has(event)) {
      this.eventListeners.set(event, [])
    }
    this.eventListeners.get(event)?.push(listener as Function)
  }

  off<K extends keyof CollaborationEvents>(
    event: K,
    listener: CollaborationEvents[K]
  ) {
    const listeners = this.eventListeners.get(event)
    if (listeners) {
      const index = listeners.indexOf(listener as Function)
      if (index > -1) {
        listeners.splice(index, 1)
      }
    }
  }

  private emit(event: string, data: any) {
    const listeners = this.eventListeners.get(event)
    if (listeners) {
      listeners.forEach(listener => listener(data))
    }
  }

  // Deck collaboration
  async joinDeck(deckId: string) {
    if (!this.socket?.connected) {
      await this.connect()
    }

    if (this.socket?.connected) {
      this.socket.emit('join_deck', { deck_id: deckId })
      this.currentDeck = deckId
    }
  }

  async leaveDeck(deckId: string) {
    if (this.socket?.connected) {
      this.socket.emit('leave_deck', { deck_id: deckId })
      if (this.currentDeck === deckId) {
        this.currentDeck = null
      }
    }
  }

  // Content updates
  sendSlideUpdate(slideId: string, changes: any) {
    if (this.socket?.connected && this.currentDeck) {
      this.socket.emit('slide_update', {
        slide_id: slideId,
        changes
      })
    }
  }

  // Cursor tracking
  sendCursorMove(slideId: string, position: { x: number; y: number }) {
    if (this.socket?.connected && this.currentDeck) {
      this.socket.emit('cursor_move', {
        slide_id: slideId,
        position
      })
    }
  }

  // Comments
  addComment(slideId: string, comment: string, position?: { x: number; y: number }) {
    if (this.socket?.connected && this.currentDeck) {
      this.socket.emit('add_comment', {
        slide_id: slideId,
        comment,
        position
      })
    }
  }

  // Typing indicators
  startTyping(slideId: string, elementId?: string) {
    if (this.socket?.connected && this.currentDeck) {
      this.socket.emit('typing_start', {
        slide_id: slideId,
        element_id: elementId
      })
    }
  }

  stopTyping(slideId: string, elementId?: string) {
    if (this.socket?.connected && this.currentDeck) {
      this.socket.emit('typing_stop', {
        slide_id: slideId,
        element_id: elementId
      })
    }
  }

  // Utility methods
  isConnected(): boolean {
    return this.socket?.connected || false
  }

  getCurrentDeck(): string | null {
    return this.currentDeck
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect()
      this.socket = null
      this.currentDeck = null
      this.eventListeners.clear()
    }
  }

  // Reconnect with new token
  async reconnectWithAuth() {
    this.disconnect()
    await this.connect()
  }
}

// Export singleton instance
export const collaborationService = new CollaborationService()
export default collaborationService