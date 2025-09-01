"""
File ingestion routes
"""
import json
from typing import Dict, Any

from fastapi import APIRouter, Depends, UploadFile, File, Form, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas import JobResponse, FileUploadResponse
from app.services.ingestion import FileIngestionService
from app.services.storage import StorageService

router = APIRouter()


@router.post("/upload", response_model=dict)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    options: str = Form("{}"),  # JSON string of IngestionOptions
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload and process file for ingestion"""
    try:
        # Parse options
        ingestion_options = json.loads(options) if options else {}
        
        # Initialize services
        storage_service = StorageService()
        ingestion_service = FileIngestionService(storage_service)
        
        # Process file
        result = await ingestion_service.process_file(
            file=file,
            user_id=str(current_user.id),
            organization_id=str(current_user.organization_id),
            options=ingestion_options
        )
        
        # Save asset to database
        db.add(result["asset"])
        await db.commit()
        
        return {
            "ingest_id": result["ingest_id"],
            "status": result["status"],
            "filename": file.filename,
            "extracted_content": result["extracted_content"]
        }
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid options JSON")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{ingest_id}/status")
async def get_ingestion_status(
    ingest_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get file ingestion status"""
    from sqlalchemy import select
    from app.models import Asset
    
    # Get asset by ID
    result = await db.execute(
        select(Asset).where(
            Asset.id == ingest_id,
            Asset.organization_id == str(current_user.organization_id)
        )
    )
    asset = result.scalar_one_or_none()
    
    if not asset:
        raise HTTPException(status_code=404, detail="Ingestion not found")
    
    return {
        "status": "completed",
        "progress": 100,
        "filename": asset.original_filename,
        "content_type": asset.content_type,
        "size_bytes": asset.size_bytes,
        "public_url": asset.public_url,
        "created_at": asset.created_at
    }


@router.post("/topic", response_model=dict)
async def ingest_topic(
    topic: str = Form(...),
    audience: str = Form(None),
    tone: str = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Process topic for AI generation"""
    from uuid import uuid4
    
    # Create a simple topic ingestion record
    ingest_id = str(uuid4())
    
    topic_content = {
        "text": topic,
        "audience": audience,
        "tone": tone,
        "word_count": len(topic.split()),
        "language": "en",  # Could detect language here
        "structure": {
            "type": "topic",
            "user_provided": True
        }
    }
    
    return {
        "ingest_id": ingest_id,
        "status": "completed",
        "extracted_content": topic_content
    }