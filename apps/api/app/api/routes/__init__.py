"""
Main API router that includes all sub-routers
"""
from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.organizations import router as organizations_router
from app.api.routes.projects import router as projects_router
from app.api.routes.decks import router as decks_router
from app.api.routes.templates import router as templates_router
from app.api.routes.ai import router as ai_router
from app.api.routes.ingestion import router as ingestion_router
from app.api.routes.exports import router as exports_router
from app.api.routes.dynamic_bindings import router as dynamic_bindings_router
from app.api.routes.comments import router as comments_router
from app.api.routes.files import router as files_router
from app.api.routes.collaboration import router as collaboration_router
from app.api.routes.billing import router as billing_router
from app.api.routes.usage import router as usage_router
from app.api.routes.monitoring import router as monitoring_router

api_router = APIRouter()

# Include all route modules
api_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_router.include_router(organizations_router, prefix="/organizations", tags=["Organizations"])
api_router.include_router(projects_router, prefix="/projects", tags=["Projects"])
api_router.include_router(decks_router, prefix="/decks", tags=["Decks"])
api_router.include_router(templates_router, prefix="/templates", tags=["Templates"])
api_router.include_router(ai_router, prefix="/ai", tags=["AI Generation"])
api_router.include_router(ingestion_router, prefix="/ingest", tags=["File Ingestion"])
api_router.include_router(exports_router, prefix="/exports", tags=["Exports"])
api_router.include_router(dynamic_bindings_router, prefix="/bindings", tags=["Dynamic Bindings"])
api_router.include_router(comments_router, prefix="/comments", tags=["Comments"])
api_router.include_router(files_router, prefix="/files", tags=["File Management"])
api_router.include_router(collaboration_router, prefix="/collaboration", tags=["Real-time Collaboration"])
api_router.include_router(billing_router, prefix="/billing", tags=["Billing & Subscriptions"])
api_router.include_router(usage_router, prefix="/usage", tags=["Usage Tracking"])
api_router.include_router(monitoring_router, prefix="/monitoring", tags=["Monitoring & Health"])