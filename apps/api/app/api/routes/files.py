"""
File management routes
"""
import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.services.file_manager import FileManager
from app.schemas import FileUploadResponseEnhanced, FileInfoResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/upload", response_model=FileUploadResponseEnhanced)
async def upload_file(
    file: UploadFile = File(...),
    folder: str = Form(default="uploads"),
    metadata: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a file"""
    try:
        file_manager = FileManager()
        
        # Parse metadata if provided
        file_metadata = {}
        if metadata:
            import json
            file_metadata = json.loads(metadata)
        
        # Read file content
        content = await file.read()
        
        result = await file_manager.upload_file(
            content=content,
            filename=file.filename,
            folder=folder,
            organization_id=str(current_user.organization_id),
            user_id=str(current_user.id),
            metadata=file_metadata
        )
        
        return FileUploadResponseEnhanced(
            file_path=result['file_path'],
            storage_url=result['storage_url'],
            cdn_urls=result['cdn_urls'],
            content_type=result['content_type'],
            size=result['size'],
            metadata=result['metadata']
        )
        
    except Exception as e:
        logger.error(f"File upload failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.post("/bulk-upload")
async def bulk_upload_files(
    files: List[UploadFile] = File(...),
    folder: str = Form(default="uploads"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload multiple files"""
    try:
        file_manager = FileManager()
        
        # Prepare file data
        file_data = []
        for file in files:
            content = await file.read()
            file_data.append({
                'content': content,
                'filename': file.filename
            })
        
        results = await file_manager.bulk_upload(
            files=file_data,
            folder=folder,
            organization_id=str(current_user.organization_id),
            user_id=str(current_user.id)
        )
        
        return {"files": results}
        
    except Exception as e:
        logger.error(f"Bulk upload failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Bulk upload failed: {str(e)}")


@router.delete("/{file_path:path}")
async def delete_file(
    file_path: str,
    purge_cdn: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a file"""
    try:
        file_manager = FileManager()
        
        success = await file_manager.delete_file(file_path, purge_cdn)
        
        if success:
            return {"message": "File deleted successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to delete file")
            
    except Exception as e:
        logger.error(f"File deletion failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Deletion failed: {str(e)}")


@router.get("/{file_path:path}/info", response_model=FileInfoResponse)
async def get_file_info(
    file_path: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get file information"""
    try:
        file_manager = FileManager()
        
        file_info = await file_manager.get_file_info(file_path)
        
        if not file_info:
            raise HTTPException(status_code=404, detail="File not found")
        
        return FileInfoResponse(**file_info)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get file info: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get file info: {str(e)}")


@router.get("/{file_path:path}/url")
async def get_file_url(
    file_path: str,
    expires_in: int = Query(default=3600, description="URL expiration in seconds"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get pre-signed URL for file access"""
    try:
        file_manager = FileManager()
        
        url = await file_manager.storage.get_file_url(file_path, expires_in)
        
        return {"url": url, "expires_in": expires_in}
        
    except Exception as e:
        logger.error(f"Failed to generate file URL: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate URL: {str(e)}")


@router.get("/{file_path:path}/redirect")
async def redirect_to_file(
    file_path: str,
    expires_in: int = Query(default=3600),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Redirect to file URL (for direct access)"""
    try:
        file_manager = FileManager()
        
        url = await file_manager.storage.get_file_url(file_path, expires_in)
        
        return RedirectResponse(url=url, status_code=302)
        
    except Exception as e:
        logger.error(f"Failed to redirect to file: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to access file: {str(e)}")


@router.post("/optimize")
async def optimize_files(
    file_paths: List[str],
    force_regenerate: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Optimize existing files (regenerate variants, update cache)"""
    try:
        file_manager = FileManager()
        
        results = await file_manager.optimize_existing_files(file_paths, force_regenerate)
        
        return results
        
    except Exception as e:
        logger.error(f"File optimization failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@router.post("/purge-cache")
async def purge_cdn_cache(
    file_paths: List[str],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Purge CDN cache for specific files"""
    try:
        file_manager = FileManager()
        
        success = await file_manager.cdn.purge_cache(file_paths)
        
        return {"success": success, "files_purged": len(file_paths)}
        
    except Exception as e:
        logger.error(f"Cache purge failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Cache purge failed: {str(e)}")


@router.get("/cdn/status")
async def get_cdn_status(
    current_user: User = Depends(get_current_user),
):
    """Get CDN configuration status"""
    file_manager = FileManager()
    
    return {
        "cdn_enabled": file_manager.cdn.enabled,
        "cdn_url": file_manager.cdn.cdn_url,
        "cache_ttl": file_manager.cdn.cache_ttl,
        "storage_type": file_manager.storage.storage_type
    }