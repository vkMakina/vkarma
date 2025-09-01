"""
Job queue system for background processing using Redis
"""
import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Callable, List
from uuid import uuid4

import redis.asyncio as redis
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ProcessingError
from app.models import Job

logger = logging.getLogger(__name__)
settings = get_settings()


class JobQueue:
    """Redis-based job queue for background processing"""
    
    def __init__(self):
        self.redis_client = None
        self.workers = {}
        self.is_running = False
        
    async def connect(self):
        """Connect to Redis"""
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                encoding='utf-8',
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True,
                socket_keepalive_options={}
            )
            
            # Test connection
            await self.redis_client.ping()
            logger.info("Connected to Redis job queue")
            
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise ProcessingError(f"Redis connection failed: {str(e)}")
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Disconnected from Redis")
    
    async def enqueue_job(
        self,
        queue_name: str,
        job_type: str,
        payload: Dict[str, Any],
        priority: int = 0,
        delay: Optional[int] = None,
        retry_attempts: int = 3
    ) -> str:
        """Enqueue a job for background processing"""
        
        job_id = str(uuid4())
        job_data = {
            'id': job_id,
            'type': job_type,
            'payload': payload,
            'priority': priority,
            'retry_attempts': retry_attempts,
            'max_retries': retry_attempts,
            'created_at': datetime.utcnow().isoformat(),
            'status': 'pending'
        }
        
        if delay:
            # Delayed job
            run_at = datetime.utcnow() + timedelta(seconds=delay)
            job_data['run_at'] = run_at.isoformat()
            await self.redis_client.zadd(
                f"queue:{queue_name}:delayed",
                {json.dumps(job_data): run_at.timestamp()}
            )
        else:
            # Immediate job
            await self.redis_client.lpush(
                f"queue:{queue_name}",
                json.dumps(job_data)
            )
        
        logger.info(f"Enqueued job {job_id} to queue {queue_name}")
        return job_id
    
    async def dequeue_job(self, queue_name: str, timeout: int = 5) -> Optional[Dict[str, Any]]:
        """Dequeue a job from the queue"""
        
        # First check for delayed jobs that are ready
        await self._process_delayed_jobs(queue_name)
        
        # Then get next job from queue
        result = await self.redis_client.brpop(f"queue:{queue_name}", timeout=timeout)
        
        if result:
            _, job_data_str = result
            job_data = json.loads(job_data_str)
            
            # Mark as processing
            job_data['status'] = 'processing'
            job_data['started_at'] = datetime.utcnow().isoformat()
            
            # Add to processing set for tracking
            await self.redis_client.hset(
                f"processing:{queue_name}",
                job_data['id'],
                json.dumps(job_data)
            )
            
            return job_data
        
        return None
    
    async def complete_job(self, queue_name: str, job_id: str, result: Any = None):
        """Mark job as completed"""
        
        job_key = f"processing:{queue_name}"
        job_data_str = await self.redis_client.hget(job_key, job_id)
        
        if job_data_str:
            job_data = json.loads(job_data_str)
            job_data['status'] = 'completed'
            job_data['completed_at'] = datetime.utcnow().isoformat()
            job_data['result'] = result
            
            # Move to completed set
            await self.redis_client.hset(
                f"completed:{queue_name}",
                job_id,
                json.dumps(job_data)
            )
            
            # Remove from processing
            await self.redis_client.hdel(job_key, job_id)
            
            # Set TTL for completed jobs (24 hours)
            await self.redis_client.expire(f"completed:{queue_name}", 86400)
            
            logger.info(f"Job {job_id} completed successfully")
    
    async def fail_job(self, queue_name: str, job_id: str, error: str):
        """Mark job as failed and handle retries"""
        
        job_key = f"processing:{queue_name}"
        job_data_str = await self.redis_client.hget(job_key, job_id)
        
        if job_data_str:
            job_data = json.loads(job_data_str)
            job_data['retry_attempts'] -= 1
            job_data['last_error'] = error
            job_data['failed_at'] = datetime.utcnow().isoformat()
            
            if job_data['retry_attempts'] > 0:
                # Retry with exponential backoff
                delay = (job_data['max_retries'] - job_data['retry_attempts']) ** 2 * 60
                run_at = datetime.utcnow() + timedelta(seconds=delay)
                job_data['run_at'] = run_at.isoformat()
                job_data['status'] = 'retrying'
                
                # Add to delayed queue for retry
                await self.redis_client.zadd(
                    f"queue:{queue_name}:delayed",
                    {json.dumps(job_data): run_at.timestamp()}
                )
                
                logger.warning(f"Job {job_id} failed, retrying in {delay} seconds. Attempts left: {job_data['retry_attempts']}")
            else:
                # Max retries exceeded
                job_data['status'] = 'failed'
                
                # Move to failed set
                await self.redis_client.hset(
                    f"failed:{queue_name}",
                    job_id,
                    json.dumps(job_data)
                )
                
                logger.error(f"Job {job_id} failed permanently: {error}")
            
            # Remove from processing
            await self.redis_client.hdel(job_key, job_id)
    
    async def get_job_status(self, queue_name: str, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job status"""
        
        # Check processing jobs
        job_data_str = await self.redis_client.hget(f"processing:{queue_name}", job_id)
        if job_data_str:
            return json.loads(job_data_str)
        
        # Check completed jobs
        job_data_str = await self.redis_client.hget(f"completed:{queue_name}", job_id)
        if job_data_str:
            return json.loads(job_data_str)
        
        # Check failed jobs
        job_data_str = await self.redis_client.hget(f"failed:{queue_name}", job_id)
        if job_data_str:
            return json.loads(job_data_str)
        
        # Check delayed jobs
        delayed_jobs = await self.redis_client.zrange(f"queue:{queue_name}:delayed", 0, -1)
        for job_data_str in delayed_jobs:
            job_data = json.loads(job_data_str)
            if job_data['id'] == job_id:
                return job_data
        
        return None
    
    async def get_queue_stats(self, queue_name: str) -> Dict[str, int]:
        """Get queue statistics"""
        
        pending = await self.redis_client.llen(f"queue:{queue_name}")
        processing = await self.redis_client.hlen(f"processing:{queue_name}")
        completed = await self.redis_client.hlen(f"completed:{queue_name}")
        failed = await self.redis_client.hlen(f"failed:{queue_name}")
        delayed = await self.redis_client.zcard(f"queue:{queue_name}:delayed")
        
        return {
            'pending': pending,
            'processing': processing,
            'completed': completed,
            'failed': failed,
            'delayed': delayed,
            'total': pending + processing + completed + failed + delayed
        }
    
    async def _process_delayed_jobs(self, queue_name: str):
        """Move ready delayed jobs to main queue"""
        
        now = datetime.utcnow().timestamp()
        
        # Get ready jobs
        ready_jobs = await self.redis_client.zrangebyscore(
            f"queue:{queue_name}:delayed",
            0,
            now,
            withscores=False
        )
        
        if ready_jobs:
            # Move to main queue
            pipe = self.redis_client.pipeline()
            for job_data_str in ready_jobs:
                job_data = json.loads(job_data_str)
                job_data['status'] = 'pending'
                if 'run_at' in job_data:
                    del job_data['run_at']
                
                pipe.lpush(f"queue:{queue_name}", json.dumps(job_data))
                pipe.zrem(f"queue:{queue_name}:delayed", job_data_str)
            
            await pipe.execute()
            logger.info(f"Moved {len(ready_jobs)} delayed jobs to {queue_name} queue")
    
    async def purge_queue(self, queue_name: str):
        """Purge all jobs from queue"""
        
        keys_to_delete = [
            f"queue:{queue_name}",
            f"queue:{queue_name}:delayed",
            f"processing:{queue_name}",
            f"completed:{queue_name}",
            f"failed:{queue_name}"
        ]
        
        if keys_to_delete:
            await self.redis_client.delete(*keys_to_delete)
            logger.info(f"Purged queue {queue_name}")


class Worker:
    """Worker for processing jobs from queue"""
    
    def __init__(self, queue: JobQueue, queue_name: str, worker_id: str = None):
        self.queue = queue
        self.queue_name = queue_name
        self.worker_id = worker_id or str(uuid4())[:8]
        self.handlers = {}
        self.is_running = False
        self.current_job = None
        
    def register_handler(self, job_type: str, handler: Callable):
        """Register a job handler function"""
        self.handlers[job_type] = handler
        logger.info(f"Registered handler for job type: {job_type}")
    
    async def start(self):
        """Start the worker"""
        if not self.queue.redis_client:
            await self.queue.connect()
        
        self.is_running = True
        logger.info(f"Worker {self.worker_id} started for queue {self.queue_name}")
        
        while self.is_running:
            try:
                # Get next job
                job_data = await self.queue.dequeue_job(self.queue_name)
                
                if job_data:
                    self.current_job = job_data
                    await self._process_job(job_data)
                    self.current_job = None
                
            except Exception as e:
                logger.error(f"Worker {self.worker_id} error: {e}", exc_info=True)
                await asyncio.sleep(5)  # Brief pause on error
        
        logger.info(f"Worker {self.worker_id} stopped")
    
    async def stop(self):
        """Stop the worker"""
        self.is_running = False
        
        # Wait for current job to finish
        if self.current_job:
            logger.info(f"Worker {self.worker_id} waiting for current job to finish...")
            while self.current_job:
                await asyncio.sleep(0.1)
    
    async def _process_job(self, job_data: Dict[str, Any]):
        """Process a single job"""
        
        job_id = job_data['id']
        job_type = job_data['type']
        payload = job_data['payload']
        
        logger.info(f"Worker {self.worker_id} processing job {job_id} of type {job_type}")
        
        try:
            # Get handler
            handler = self.handlers.get(job_type)
            if not handler:
                raise ProcessingError(f"No handler registered for job type: {job_type}")
            
            # Execute handler
            if asyncio.iscoroutinefunction(handler):
                result = await handler(payload)
            else:
                result = handler(payload)
            
            # Mark as completed
            await self.queue.complete_job(self.queue_name, job_id, result)
            
        except Exception as e:
            error_msg = f"Job {job_id} failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            await self.queue.fail_job(self.queue_name, job_id, error_msg)


# Global queue instance
job_queue = JobQueue()


async def start_workers():
    """Start background workers"""
    
    await job_queue.connect()
    
    # Create workers for different job types
    workers = []
    
    # AI worker for outline/slide generation
    ai_worker = Worker(job_queue, "ai_jobs", "ai_worker")
    ai_worker.register_handler("outline_generation", process_outline_job)
    ai_worker.register_handler("slide_generation", process_slide_job)
    ai_worker.register_handler("rewrite", process_rewrite_job)
    workers.append(ai_worker)
    
    # Export worker
    export_worker = Worker(job_queue, "export_jobs", "export_worker")
    export_worker.register_handler("export", process_export_job)
    workers.append(export_worker)
    
    # Ingestion worker
    ingestion_worker = Worker(job_queue, "ingestion_jobs", "ingestion_worker")
    ingestion_worker.register_handler("ingestion", process_ingestion_job)
    workers.append(ingestion_worker)
    
    # Start all workers
    tasks = []
    for worker in workers:
        task = asyncio.create_task(worker.start())
        tasks.append(task)
    
    logger.info(f"Started {len(workers)} workers")
    return workers, tasks


async def stop_workers(workers: List[Worker]):
    """Stop all workers gracefully"""
    
    for worker in workers:
        await worker.stop()
    
    await job_queue.disconnect()
    logger.info("All workers stopped")


# Job handler functions (these would import the actual services)
async def process_outline_job(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Process outline generation job"""
    # This would use the AIService
    from app.services.ai import AIService
    
    ai_service = AIService()
    result = await ai_service.generate_outline(
        source_content=payload.get('source', ''),
        source_type=payload.get('source_type', 'topic'),
        audience=payload.get('audience'),
        tone=payload.get('tone'),
        slide_count=payload.get('slide_count'),
        language=payload.get('language', 'en')
    )
    
    return {'outline': result}


async def process_slide_job(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Process slide generation job"""
    # This would use the SlideGenerationService
    from app.services.slide_generation import SlideGenerationService
    
    slide_service = SlideGenerationService()
    result = await slide_service.generate_slides_from_outline(
        outline=payload.get('outline', {}),
        template_id=payload.get('template_id'),
        brand_kit_id=payload.get('brand_kit_id'),
        options=payload.get('options', {})
    )
    
    return {'deck': result}


async def process_rewrite_job(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Process content rewrite job"""
    from app.services.ai import AIService
    
    ai_service = AIService()
    result = await ai_service.rewrite_content(
        original_content=payload.get('original_content', ''),
        instruction=payload.get('instruction', ''),
        context=payload.get('context', {})
    )
    
    return {'rewritten_content': result}


async def process_export_job(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Process export job"""
    from app.services.export import ExportService
    
    export_service = ExportService()
    result = await export_service.export_deck(
        deck_data=payload.get('deck_data', {}),
        export_format=payload.get('format', 'pptx'),
        options=payload.get('options', {})
    )
    
    return result


async def process_ingestion_job(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Process file ingestion job"""
    from app.services.ingestion import FileIngestionService
    
    ingestion_service = FileIngestionService()
    result = await ingestion_service.process_file(
        file_data=payload.get('file_data', b''),
        filename=payload.get('filename', ''),
        content_type=payload.get('content_type', ''),
        options=payload.get('options', {})
    )
    
    return result