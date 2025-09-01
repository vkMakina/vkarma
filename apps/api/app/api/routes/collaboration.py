"""
Collaboration routes for real-time features
"""
import logging
from typing import Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.services.collaboration import collaboration_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/stats")
async def get_collaboration_stats(
    current_user: User = Depends(get_current_user),
):
    """Get collaboration statistics"""
    try:
        stats = collaboration_service.get_stats()
        return stats
    except Exception as e:
        logger.error(f"Failed to get collaboration stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get stats")


@router.get("/deck/{deck_id}/collaborators")
async def get_deck_collaborators(
    deck_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get active collaborators for a deck"""
    try:
        collaborators = await collaboration_service._get_deck_collaborators(str(deck_id))
        return {"collaborators": collaborators}
    except Exception as e:
        logger.error(f"Failed to get deck collaborators: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get collaborators")


@router.post("/deck/{deck_id}/broadcast")
async def broadcast_deck_update(
    deck_id: UUID,
    update_data: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Broadcast update to all deck collaborators"""
    try:
        update_type = update_data.get('type', 'generic')
        data = update_data.get('data', {})
        
        await collaboration_service.broadcast_deck_update(
            str(deck_id), 
            update_type, 
            data
        )
        
        return {"message": "Update broadcasted successfully"}
    except Exception as e:
        logger.error(f"Failed to broadcast deck update: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to broadcast update")


@router.post("/user/{user_id}/notify")
async def notify_user(
    user_id: UUID,
    notification_data: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send notification to specific user"""
    try:
        notification_type = notification_data.get('type', 'generic')
        data = notification_data.get('data', {})
        
        await collaboration_service.notify_user(
            str(user_id),
            notification_type,
            data
        )
        
        return {"message": "Notification sent successfully"}
    except Exception as e:
        logger.error(f"Failed to send notification: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to send notification")


@router.get("/presence")
async def get_user_presence(
    current_user: User = Depends(get_current_user),
):
    """Get current user's presence status"""
    try:
        user_id = str(current_user.id)
        sessions = collaboration_service.user_sessions.get(user_id, set())
        
        is_online = len(sessions) > 0
        active_sessions = len(sessions)
        
        current_deck = None
        if sessions:
            # Get the deck from the most recent session
            for sid in sessions:
                session = collaboration_service.active_sessions.get(sid)
                if session and session.get('current_deck'):
                    current_deck = session['current_deck']
                    break
        
        return {
            "user_id": user_id,
            "is_online": is_online,
            "active_sessions": active_sessions,
            "current_deck": current_deck
        }
    except Exception as e:
        logger.error(f"Failed to get user presence: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get presence")


@router.get("/active-users")
async def get_active_users(
    current_user: User = Depends(get_current_user),
):
    """Get list of currently active users"""
    try:
        active_users = []
        
        for user_id, sessions in collaboration_service.user_sessions.items():
            if sessions:  # User has active sessions
                # Get user info from any session
                session_info = None
                for sid in sessions:
                    session = collaboration_service.active_sessions.get(sid)
                    if session:
                        session_info = session
                        break
                
                if session_info:
                    active_users.append({
                        "user_id": user_id,
                        "user_name": session_info['user_name'],
                        "user_avatar": session_info.get('user_avatar'),
                        "current_deck": session_info.get('current_deck'),
                        "session_count": len(sessions)
                    })
        
        return {"active_users": active_users}
    except Exception as e:
        logger.error(f"Failed to get active users: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get active users")