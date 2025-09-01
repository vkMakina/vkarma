"""
File management service integrating storage and CDN
"""
import asyncio
import logging
from typing import Optional, Dict, Any, List, Union, BinaryIO
from pathlib import Path
import mimetypes
from datetime import datetime
import uuid

from app.services.storage import StorageService
from app.services.cdn import CDNService
from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)
settings = get_settings()


class FileManager:
    """Unified file management service"""
    
    def __init__(self):
        self.storage = StorageService()
        self.cdn = CDNService()
    
    async def upload_file(
        self,
        content: Union[bytes, BinaryIO],
        filename: str,
        folder: str = "uploads",
        organization_id: Optional[str] = None,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Upload file with automatic path generation and optimization"""
        
        # Generate file path
        file_path = self._generate_file_path(filename, folder, organization_id, user_id)
        
        # Determine content type
        content_type = self._get_content_type(filename)
        
        # Prepare content
        if hasattr(content, 'read'):
            content = content.read()
        
        # Prepare metadata
        file_metadata = {
            'original_filename': filename,
            'uploaded_at': datetime.utcnow().isoformat(),
            'content_type': content_type,
            **(metadata or {})
        }
        
        if user_id:
            file_metadata['uploaded_by'] = user_id
        if organization_id:
            file_metadata['organization_id'] = organization_id
        
        try:
            # Upload to storage
            storage_url = await self.storage.upload_file(
                content, file_path, content_type, file_metadata
            )
            
            # Get optimized URLs
            optimized_urls = self._get_optimized_urls(file_path, content_type)
            
            # Preload into CDN if enabled
            if self.cdn.enabled:
                await self.cdn.preload_files([file_path])
            
            return {
                'file_path': file_path,
                'storage_url': storage_url,
                'cdn_urls': optimized_urls,
                'content_type': content_type,
                'size': len(content),
                'metadata': file_metadata
            }
            
        except Exception as e:
            logger.error(f"File upload failed: {e}", exc_info=True)
            raise ExternalServiceError("File Manager", f"Upload failed: {str(e)}")
    
    async def delete_file(self, file_path: str, purge_cdn: bool = True) -> bool:
        """Delete file from storage and optionally purge from CDN"""
        try:
            # Delete from storage
            await self.storage.delete_file(file_path)
            
            # Purge from CDN
            if purge_cdn and self.cdn.enabled:
                await self.cdn.purge_cache([file_path])
            
            return True
            
        except Exception as e:
            logger.error(f"File deletion failed: {e}", exc_info=True)
            raise ExternalServiceError("File Manager", f"Deletion failed: {str(e)}")
    
    async def get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive file information"""
        try:\n            # Get storage metadata\n            storage_metadata = await self.storage.get_file_metadata(file_path)\n            if not storage_metadata:\n                return None\n            \n            # Get CDN cache status\n            cache_status = await self.cdn.get_cache_status(file_path)\n            \n            # Get optimized URLs\n            content_type = storage_metadata.get('content_type', '')\n            optimized_urls = self._get_optimized_urls(file_path, content_type)\n            \n            return {\n                'file_path': file_path,\n                'storage_metadata': storage_metadata,\n                'cdn_cache': cache_status,\n                'optimized_urls': optimized_urls,\n                'exists': True\n            }\n            \n        except Exception as e:\n            logger.error(f\"Failed to get file info: {e}\", exc_info=True)\n            return None\n    \n    async def copy_file(\n        self, \n        source_path: str, \n        destination_path: str,\n        new_metadata: Optional[Dict[str, str]] = None\n    ) -> Dict[str, Any]:\n        \"\"\"Copy file to new location\"\"\"\n        try:\n            # This would require reading from source and uploading to destination\n            # For now, raise not implemented\n            raise NotImplementedError(\"File copying not yet implemented\")\n            \n        except Exception as e:\n            logger.error(f\"File copy failed: {e}\", exc_info=True)\n            raise ExternalServiceError(\"File Manager\", f\"Copy failed: {str(e)}\")\n    \n    async def bulk_upload(\n        self, \n        files: List[Dict[str, Any]],\n        folder: str = \"uploads\",\n        organization_id: Optional[str] = None,\n        user_id: Optional[str] = None\n    ) -> List[Dict[str, Any]]:\n        \"\"\"Upload multiple files concurrently\"\"\"\n        tasks = []\n        \n        for file_data in files:\n            task = self.upload_file(\n                content=file_data['content'],\n                filename=file_data['filename'],\n                folder=folder,\n                organization_id=organization_id,\n                user_id=user_id,\n                metadata=file_data.get('metadata')\n            )\n            tasks.append(task)\n        \n        results = await asyncio.gather(*tasks, return_exceptions=True)\n        \n        # Process results\n        upload_results = []\n        for i, result in enumerate(results):\n            if isinstance(result, Exception):\n                upload_results.append({\n                    'filename': files[i]['filename'],\n                    'success': False,\n                    'error': str(result)\n                })\n            else:\n                upload_results.append({\n                    'filename': files[i]['filename'],\n                    'success': True,\n                    **result\n                })\n        \n        return upload_results\n    \n    def _generate_file_path(\n        self, \n        filename: str, \n        folder: str,\n        organization_id: Optional[str] = None,\n        user_id: Optional[str] = None\n    ) -> str:\n        \"\"\"Generate organized file path\"\"\"\n        # Create path components\n        path_parts = []\n        \n        if organization_id:\n            path_parts.append(f\"org-{organization_id}\")\n        \n        path_parts.append(folder)\n        \n        # Add date-based organization\n        now = datetime.utcnow()\n        path_parts.extend([str(now.year), f\"{now.month:02d}\"])\n        \n        # Generate unique filename\n        file_id = str(uuid.uuid4())\n        file_ext = Path(filename).suffix.lower()\n        unique_filename = f\"{file_id}{file_ext}\"\n        \n        path_parts.append(unique_filename)\n        \n        return \"/\".join(path_parts)\n    \n    def _get_content_type(self, filename: str) -> str:\n        \"\"\"Determine content type from filename\"\"\"\n        content_type, _ = mimetypes.guess_type(filename)\n        return content_type or 'application/octet-stream'\n    \n    def _get_optimized_urls(self, file_path: str, content_type: str) -> Dict[str, Any]:\n        \"\"\"Get optimized URLs for different use cases\"\"\"\n        urls = {'original': file_path}\n        \n        if not self.cdn.enabled:\n            return urls\n        \n        # Image optimizations\n        if content_type.startswith('image/'):\n            urls['variants'] = self.cdn.get_image_variants(file_path)\n            urls['webp'] = self.cdn.get_webp_fallback(file_path)\n            \n            # Responsive srcset\n            sizes = [320, 640, 768, 1024, 1280, 1920]\n            urls['srcset'] = self.cdn.get_srcset(file_path, sizes)\n        \n        # Video optimizations\n        elif content_type.startswith('video/'):\n            urls['variants'] = self.cdn.get_video_variants(file_path)\n        \n        # Document optimizations\n        elif content_type in ['application/pdf', 'application/msword']:\n            urls['thumbnail'] = self.cdn.get_optimized_url(\n                file_path, \n                {'width': 200, 'height': 250, 'format': 'jpg'}\n            )\n        \n        return urls\n    \n    async def optimize_existing_files(\n        self, \n        file_paths: List[str],\n        force_regenerate: bool = False\n    ) -> Dict[str, Any]:\n        \"\"\"Optimize existing files (regenerate variants, update cache)\"\"\"\n        results = {\n            'processed': 0,\n            'errors': [],\n            'optimized_urls': {}\n        }\n        \n        for file_path in file_paths:\n            try:\n                # Get file info\n                file_info = await self.get_file_info(file_path)\n                if not file_info:\n                    results['errors'].append(f\"File not found: {file_path}\")\n                    continue\n                \n                content_type = file_info['storage_metadata'].get('content_type', '')\n                \n                # Generate optimized URLs\n                optimized_urls = self._get_optimized_urls(file_path, content_type)\n                results['optimized_urls'][file_path] = optimized_urls\n                \n                # Preload into CDN\n                if self.cdn.enabled:\n                    await self.cdn.preload_files([file_path])\n                \n                results['processed'] += 1\n                \n            except Exception as e:\n                results['errors'].append(f\"Error processing {file_path}: {str(e)}\")\n        \n        return results