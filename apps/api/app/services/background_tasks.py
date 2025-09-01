"""
Background task for refreshing dynamic bindings
"""
import asyncio
import logging
from datetime import datetime
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.models import DynamicBinding
from app.services.dynamic_elements import DynamicElementsService

logger = logging.getLogger(__name__)


class DynamicBindingRefreshTask:
    """Background task to refresh dynamic bindings"""
    
    def __init__(self):
        self.is_running = False
        self.refresh_interval = 60  # seconds
    
    async def start(self):
        """Start the background refresh task"""
        if self.is_running:
            logger.warning("Dynamic binding refresh task is already running")
            return
        
        self.is_running = True
        logger.info("Starting dynamic binding refresh task")
        
        while self.is_running:
            try:
                await self.refresh_bindings()
            except Exception as e:
                logger.error(f"Error in dynamic binding refresh task: {e}", exc_info=True)
            
            # Wait before next refresh cycle
            await asyncio.sleep(self.refresh_interval)
    
    async def stop(self):
        """Stop the background refresh task"""
        self.is_running = False
        logger.info("Stopping dynamic binding refresh task")
    
    async def refresh_bindings(self):
        """Refresh all active bindings that need updating"""
        
        async for db in get_async_session():
            try:
                # Get all active bindings
                result = await db.execute(
                    select(DynamicBinding).where(DynamicBinding.is_active == True)
                )
                bindings = result.scalars().all()
                
                if not bindings:
                    logger.debug("No active bindings to refresh")
                    return
                
                logger.info(f"Checking {len(bindings)} active bindings for refresh")
                
                async with DynamicElementsService(db) as service:
                    refreshed_count = 0
                    failed_count = 0
                    
                    for binding in bindings:
                        try:
                            binding_dict = service._binding_to_dict(binding)
                            
                            # Check if binding should be refreshed
                            should_refresh = await service.should_refresh_binding(binding_dict)
                            
                            if should_refresh:
                                logger.debug(f"Refreshing binding {binding.id} - {binding.name}")
                                await service.fetch_data(str(binding.id))
                                refreshed_count += 1
                            
                        except Exception as e:
                            logger.warning(f"Failed to refresh binding {binding.id}: {e}")
                            failed_count += 1
                    
                    if refreshed_count > 0 or failed_count > 0:
                        logger.info(f"Refresh cycle complete: {refreshed_count} refreshed, {failed_count} failed")
                
            except Exception as e:
                logger.error(f"Error in binding refresh cycle: {e}", exc_info=True)
            finally:
                await db.close()


# Global task instance
refresh_task = DynamicBindingRefreshTask()


async def start_background_tasks():
    """Start all background tasks"""
    asyncio.create_task(refresh_task.start())


async def stop_background_tasks():
    """Stop all background tasks"""
    await refresh_task.stop()