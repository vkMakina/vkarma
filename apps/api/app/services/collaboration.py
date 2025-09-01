"""
Real-time collaboration service using Socket.IO
"""
import asyncio
import logging
from typing import Dict, List, Any, Optional, Set
from uuid import UUID

import socketio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.services.auth import AuthService
from app.models import User, Deck, Comment

logger = logging.getLogger(__name__)
settings = get_settings()


class CollaborationService:
    """Service for real-time collaboration features"""
    
    def __init__(self):
        self.sio = socketio.AsyncServer(
            cors_allowed_origins="*",
            async_mode='asgi',
            logger=True,
            engineio_logger=True
        )
        
        # Store active sessions and rooms
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        self.deck_rooms: Dict[str, Set[str]] = {}  # deck_id -> set of session_ids
        self.user_sessions: Dict[str, Set[str]] = {}  # user_id -> set of session_ids
        
        self._setup_event_handlers()
    
    def _setup_event_handlers(self):
        """Set up Socket.IO event handlers"""
        
        @self.sio.event
        async def connect(sid, environ, auth):
            """Handle client connection"""
            try:
                # Authenticate user
                token = auth.get('token') if auth else None
                if not token:
                    logger.warning(f"Connection {sid} rejected: No token provided")
                    await self.sio.disconnect(sid)
                    return False
                
                # Verify token and get user
                auth_service = AuthService()
                user = await auth_service.verify_token(token)
                if not user:
                    logger.warning(f"Connection {sid} rejected: Invalid token")
                    await self.sio.disconnect(sid)
                    return False
                
                # Store session info
                self.active_sessions[sid] = {
                    'user_id': str(user.id),
                    'user_name': user.name,
                    'user_avatar': user.avatar,
                    'connected_at': asyncio.get_event_loop().time(),
                    'current_deck': None,
                    'cursor_position': None
                }
                
                # Track user sessions
                user_id = str(user.id)
                if user_id not in self.user_sessions:
                    self.user_sessions[user_id] = set()
                self.user_sessions[user_id].add(sid)
                
                logger.info(f"User {user.name} connected with session {sid}")
                await self.sio.emit('connected', {'status': 'success'}, room=sid)
                
            except Exception as e:
                logger.error(f"Connection error: {e}", exc_info=True)
                await self.sio.disconnect(sid)
                return False
        
        @self.sio.event
        async def disconnect(sid):
            """Handle client disconnection"""
            try:
                session = self.active_sessions.get(sid)
                if session:
                    user_id = session['user_id']
                    current_deck = session.get('current_deck')
                    
                    # Leave current deck room
                    if current_deck:
                        await self._leave_deck_room(sid, current_deck)
                    
                    # Remove from user sessions
                    if user_id in self.user_sessions:
                        self.user_sessions[user_id].discard(sid)
                        if not self.user_sessions[user_id]:
                            del self.user_sessions[user_id]
                    
                    # Remove session
                    del self.active_sessions[sid]
                    
                    logger.info(f"User {session['user_name']} disconnected (session {sid})")
                
            except Exception as e:
                logger.error(f"Disconnect error: {e}", exc_info=True)
        
        @self.sio.event
        async def join_deck(sid, data):
            """Join a deck for collaboration"""
            try:
                deck_id = data.get('deck_id')
                if not deck_id:
                    await self.sio.emit('error', {'message': 'deck_id is required'}, room=sid)
                    return
                
                session = self.active_sessions.get(sid)
                if not session:
                    await self.sio.emit('error', {'message': 'Invalid session'}, room=sid)
                    return
                
                # Leave current deck if any
                current_deck = session.get('current_deck')
                if current_deck and current_deck != deck_id:
                    await self._leave_deck_room(sid, current_deck)
                
                # Join new deck room
                await self._join_deck_room(sid, deck_id)
                session['current_deck'] = deck_id
                
                # Get current collaborators
                collaborators = await self._get_deck_collaborators(deck_id)
                
                await self.sio.emit('deck_joined', {
                    'deck_id': deck_id,
                    'collaborators': collaborators
                }, room=sid)
                
                # Notify others about new collaborator
                await self.sio.emit('collaborator_joined', {
                    'user_id': session['user_id'],
                    'user_name': session['user_name'],
                    'user_avatar': session['user_avatar']
                }, room=f"deck_{deck_id}", skip_sid=sid)
                
            except Exception as e:
                logger.error(f"Join deck error: {e}", exc_info=True)
                await self.sio.emit('error', {'message': 'Failed to join deck'}, room=sid)
        
        @self.sio.event
        async def leave_deck(sid, data):
            """Leave a deck"""
            try:
                deck_id = data.get('deck_id')
                session = self.active_sessions.get(sid)
                
                if session and deck_id:
                    await self._leave_deck_room(sid, deck_id)
                    session['current_deck'] = None
                    
                    await self.sio.emit('deck_left', {'deck_id': deck_id}, room=sid)
                
            except Exception as e:
                logger.error(f"Leave deck error: {e}", exc_info=True)
        
        @self.sio.event
        async def slide_update(sid, data):
            """Handle slide content updates"""
            try:
                session = self.active_sessions.get(sid)
                if not session:
                    return
                
                deck_id = session.get('current_deck')
                if not deck_id:
                    return
                
                # Broadcast slide update to other collaborators
                update_data = {
                    'deck_id': deck_id,
                    'slide_id': data.get('slide_id'),
                    'changes': data.get('changes'),
                    'user_id': session['user_id'],
                    'user_name': session['user_name'],
                    'timestamp': asyncio.get_event_loop().time()
                }
                
                await self.sio.emit('slide_updated', update_data, 
                                  room=f"deck_{deck_id}", skip_sid=sid)
                
            except Exception as e:
                logger.error(f"Slide update error: {e}", exc_info=True)
        
        @self.sio.event
        async def cursor_move(sid, data):
            """Handle cursor movement"""
            try:
                session = self.active_sessions.get(sid)
                if not session:
                    return
                
                deck_id = session.get('current_deck')
                if not deck_id:
                    return
                
                cursor_data = {
                    'user_id': session['user_id'],
                    'user_name': session['user_name'],
                    'position': data.get('position'),
                    'slide_id': data.get('slide_id')
                }
                
                session['cursor_position'] = cursor_data
                
                # Broadcast cursor position to other collaborators
                await self.sio.emit('cursor_moved', cursor_data,
                                  room=f"deck_{deck_id}", skip_sid=sid)
                
            except Exception as e:
                logger.error(f"Cursor move error: {e}", exc_info=True)
        
        @self.sio.event
        async def add_comment(sid, data):
            """Handle adding comments"""
            try:
                session = self.active_sessions.get(sid)
                if not session:
                    return
                
                deck_id = session.get('current_deck')
                if not deck_id:
                    return
                
                comment_data = {
                    'deck_id': deck_id,
                    'slide_id': data.get('slide_id'),
                    'comment': data.get('comment'),
                    'position': data.get('position'),
                    'user_id': session['user_id'],
                    'user_name': session['user_name'],
                    'user_avatar': session['user_avatar'],
                    'timestamp': asyncio.get_event_loop().time()
                }
                
                # Broadcast comment to all collaborators
                await self.sio.emit('comment_added', comment_data,
                                  room=f"deck_{deck_id}")
                
            except Exception as e:
                logger.error(f"Add comment error: {e}", exc_info=True)
        
        @self.sio.event
        async def typing_start(sid, data):
            """Handle typing indicators"""
            try:
                session = self.active_sessions.get(sid)
                if not session:
                    return
                
                deck_id = session.get('current_deck')
                if not deck_id:
                    return
                
                typing_data = {
                    'user_id': session['user_id'],
                    'user_name': session['user_name'],
                    'slide_id': data.get('slide_id'),
                    'element_id': data.get('element_id')
                }
                
                await self.sio.emit('user_typing', typing_data,
                                  room=f"deck_{deck_id}", skip_sid=sid)
                
            except Exception as e:
                logger.error(f"Typing start error: {e}", exc_info=True)
        
        @self.sio.event
        async def typing_stop(sid, data):
            """Handle typing stop"""
            try:
                session = self.active_sessions.get(sid)
                if not session:
                    return
                
                deck_id = session.get('current_deck')
                if not deck_id:
                    return
                
                typing_data = {
                    'user_id': session['user_id'],
                    'slide_id': data.get('slide_id'),
                    'element_id': data.get('element_id')
                }
                
                await self.sio.emit('user_stopped_typing', typing_data,
                                  room=f"deck_{deck_id}", skip_sid=sid)
                
            except Exception as e:
                logger.error(f"Typing stop error: {e}", exc_info=True)
    
    async def _join_deck_room(self, sid: str, deck_id: str):
        """Join a deck room"""
        room_name = f"deck_{deck_id}"
        await self.sio.enter_room(sid, room_name)
        
        if deck_id not in self.deck_rooms:
            self.deck_rooms[deck_id] = set()
        self.deck_rooms[deck_id].add(sid)
    
    async def _leave_deck_room(self, sid: str, deck_id: str):
        """Leave a deck room"""
        room_name = f"deck_{deck_id}"
        await self.sio.leave_room(sid, room_name)
        
        if deck_id in self.deck_rooms:
            self.deck_rooms[deck_id].discard(sid)
            if not self.deck_rooms[deck_id]:
                del self.deck_rooms[deck_id]
        
        # Notify others about collaborator leaving
        session = self.active_sessions.get(sid)
        if session:
            await self.sio.emit('collaborator_left', {
                'user_id': session['user_id'],
                'user_name': session['user_name']
            }, room=room_name)
    
    async def _get_deck_collaborators(self, deck_id: str) -> List[Dict[str, Any]]:
        """Get current collaborators for a deck"""
        collaborators = []
        
        if deck_id in self.deck_rooms:
            for session_id in self.deck_rooms[deck_id]:
                session = self.active_sessions.get(session_id)
                if session:
                    collaborators.append({
                        'user_id': session['user_id'],
                        'user_name': session['user_name'],
                        'user_avatar': session['user_avatar'],
                        'cursor_position': session.get('cursor_position')
                    })
        
        return collaborators
    
    async def broadcast_deck_update(self, deck_id: str, update_type: str, data: Dict[str, Any]):
        """Broadcast deck updates to all collaborators"""
        try:
            room_name = f"deck_{deck_id}"
            await self.sio.emit('deck_update', {
                'type': update_type,
                'data': data,
                'timestamp': asyncio.get_event_loop().time()
            }, room=room_name)
            
        except Exception as e:
            logger.error(f"Broadcast deck update error: {e}", exc_info=True)
    
    async def notify_user(self, user_id: str, notification_type: str, data: Dict[str, Any]):
        """Send notification to specific user"""
        try:
            if user_id in self.user_sessions:
                for session_id in self.user_sessions[user_id]:
                    await self.sio.emit('notification', {
                        'type': notification_type,
                        'data': data,
                        'timestamp': asyncio.get_event_loop().time()
                    }, room=session_id)
                    
        except Exception as e:
            logger.error(f"Notify user error: {e}", exc_info=True)
    
    def get_asgi_app(self):
        """Get the ASGI application for Socket.IO"""
        return socketio.ASGIApp(self.sio)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get collaboration statistics"""
        return {
            'active_sessions': len(self.active_sessions),
            'active_users': len(self.user_sessions),
            'active_decks': len(self.deck_rooms),
            'total_connections': sum(len(sessions) for sessions in self.user_sessions.values())
        }


# Global collaboration service instance
collaboration_service = CollaborationService()