"""
Socket.IO integration with FastAPI
"""
import socketio
from fastapi import FastAPI
from app.services.collaboration import collaboration_service

def setup_socketio(app: FastAPI):
    """Setup Socket.IO with FastAPI application"""
    
    # Mount Socket.IO app
    socket_app = collaboration_service.get_asgi_app()
    app.mount('/socket.io', socket_app)
    
    return collaboration_service