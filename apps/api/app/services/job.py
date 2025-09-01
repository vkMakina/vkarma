"""
Job service for managing background tasks
"""
import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationError
from app.models import Job, User
from app.services.ai import AIService
from app.services.ingestion import FileIngestionService
from app.services.storage import StorageService
from app.services.slide_generation import SlideGenerationService
from app.services.export import ExportService

logger = logging.getLogger(__name__)


class JobService:
    """Service for managing background jobs"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.ai_service = AIService()
        self.slide_generation_service = SlideGenerationService(db)
        self.export_service = ExportService()
    
    async def create_job(
        self,
        user_id: str,
        job_type: str,
        payload: Dict[str, Any]
    ) -> Job:
        """Create a new background job"""
        
        job = Job(
            user_id=user_id,
            type=job_type,
            status='pending',
            payload=payload,
            progress=0
        )
        
        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)
        
        # Start job processing in background
        asyncio.create_task(self._process_job(job.id))
        
        return job
    
    async def get_job(self, job_id: str, user_id: str) -> Optional[Job]:
        """Get job by ID for user"""
        result = await self.db.execute(
            select(Job).where(
                Job.id == job_id,
                Job.user_id == user_id
            )
        )
        return result.scalar_one_or_none()
    
    async def update_job_progress(
        self,
        job_id: str,
        progress: int,
        status: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None
    ) -> None:
        """Update job progress and status"""
        
        update_data = {"progress": progress}
        
        if status:
            update_data["status"] = status
        if result is not None:
            update_data["result"] = result
        if error:
            update_data["error"] = error
        if status in ['completed', 'failed', 'cancelled']:
            update_data["completed_at"] = datetime.utcnow()
        
        await self.db.execute(
            update(Job).where(Job.id == job_id).values(**update_data)
        )
        await self.db.commit()
    
    async def _process_job(self, job_id: str) -> None:
        """Process a background job"""
        try:
            # Get job
            result = await self.db.execute(
                select(Job).where(Job.id == job_id)
            )
            job = result.scalar_one_or_none()
            
            if not job:
                logger.error(f"Job {job_id} not found")
                return
            
            # Update to processing
            await self.update_job_progress(job_id, 0, 'processing')
            
            # Route to appropriate processor
            if job.type == 'outline_generation':
                await self._process_outline_generation(job)
            elif job.type == 'slide_generation':
                await self._process_slide_generation(job)
            elif job.type == 'rewrite':
                await self._process_rewrite(job)
            elif job.type == 'export':
                await self._process_export(job)
            else:
                raise ValidationError(f"Unknown job type: {job.type}")
                
        except Exception as e:
            logger.error(f"Job {job_id} processing failed: {e}", exc_info=True)
            await self.update_job_progress(
                job_id, 
                job.progress if 'job' in locals() else 0,
                'failed',
                error=str(e)
            )
    
    async def _process_outline_generation(self, job: Job) -> None:
        """Process outline generation job"""
        try:
            payload = job.payload
            source = payload.get('source', '')
            source_type = payload.get('source_type', 'topic')
            audience = payload.get('audience')
            tone = payload.get('tone')
            slide_count = payload.get('slide_count')
            language = payload.get('language', 'en')
            
            # Update progress
            await self.update_job_progress(job.id, 25)
            
            # If source is an ingest_id, get the extracted content
            if source_type == 'document' and source.startswith('ingest_'):
                # Get asset content from database
                from app.models import Asset
                result = await self.db.execute(
                    select(Asset).where(Asset.id == source.replace('ingest_', ''))
                )
                asset = result.scalar_one_or_none()
                if asset and asset.metadata.get('extracted_content'):
                    source = asset.metadata['extracted_content'].get('text', source)
            
            # Update progress
            await self.update_job_progress(job.id, 50)
            
            # Generate outline
            outline = await self.ai_service.generate_outline(
                source_content=source,
                source_type=source_type,
                audience=audience,
                tone=tone,
                slide_count=slide_count,
                language=language
            )
            
            # Update progress
            await self.update_job_progress(job.id, 90)
            
            # Add timestamp
            outline['generatedAt'] = datetime.utcnow().isoformat()
            
            # Complete job
            await self.update_job_progress(
                job.id,
                100,
                'completed',
                result={'outline': outline}
            )
            
        except Exception as e:
            logger.error(f"Outline generation failed for job {job.id}: {e}", exc_info=True)
            raise
    
    async def _process_slide_generation(self, job: Job) -> None:
        """Process slide generation job"""
        try:
            payload = job.payload
            outline = payload.get('outline', {})
            template_id = payload.get('template_id')
            brand_kit_id = payload.get('brand_kit_id')
            options = payload.get('options', {})
            
            # Update progress
            await self.update_job_progress(job.id, 10)
            
            # Use dedicated slide generation service
            deck_data = await self.slide_generation_service.generate_slides_from_outline(
                outline=outline,
                template_id=template_id,
                brand_kit_id=brand_kit_id,
                options=options
            )
            
            # Update progress
            await self.update_job_progress(job.id, 90)
            
            # Complete job
            await self.update_job_progress(
                job.id,
                100,
                'completed',
                result={'deck': deck_data}
            )
            
        except Exception as e:
            logger.error(f"Slide generation failed for job {job.id}: {e}", exc_info=True)
            raise
    \n    async def _process_rewrite(self, job: Job) -> None:\n        \"\"\"Process content rewrite job\"\"\"\n        try:\n            payload = job.payload\n            original_content = payload.get('original_content', '')\n            instruction = payload.get('instruction', '')\n            context = payload.get('context', {})\n            \n            # Update progress\n            await self.update_job_progress(job.id, 25)\n            \n            # Rewrite content\n            rewritten_content = await self.ai_service.rewrite_content(\n                original_content,\n                instruction,\n                context\n            )\n            \n            # Update progress\n            await self.update_job_progress(job.id, 75)\n            \n            # Complete job\n            await self.update_job_progress(\n                job.id,\n                100,\n                'completed',\n                result={'rewritten_content': rewritten_content}\n            )\n            \n        except Exception as e:\n            logger.error(f\"Content rewrite failed for job {job.id}: {e}\", exc_info=True)\n            raise\n    \n    async def _process_export(self, job: Job) -> None:\n        \"\"\"Process export job\"\"\"\n        try:\n            payload = job.payload\n            deck_data = payload.get('deck_data', {})\n            export_format = payload.get('format', 'pptx')\n            options = payload.get('options', {})\n            \n            # Update progress\n            await self.update_job_progress(job.id, 25)\n            \n            # Perform export using export service\n            export_result = await self.export_service.export_deck(\n                deck_data=deck_data,\n                export_format=export_format,\n                options=options\n            )\n            \n            # Update progress\n            await self.update_job_progress(job.id, 90)\n            \n            # Complete job\n            await self.update_job_progress(\n                job.id,\n                100,\n                'completed',\n                result=export_result\n            )\n            \n        except Exception as e:\n            logger.error(f\"Export failed for job {job.id}: {e}\", exc_info=True)\n            raise