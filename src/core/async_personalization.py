"""
Asynchronous personalization loader for background loading
"""

import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class AsyncPersonalizationLoader:
    """Load personalization data in the background"""
    
    def __init__(self, session_manager):
        self.session_manager = session_manager
        self._tasks: Dict[str, asyncio.Task] = {}
    
    async def load_in_background(self, phone_number: str) -> None:
        """Start loading personalization in the background"""
        # Cancel any existing task for this user
        if phone_number in self._tasks:
            self._tasks[phone_number].cancel()
        
        # Create new background task
        task = asyncio.create_task(self._load_personalization_task(phone_number))
        self._tasks[phone_number] = task
        
        # Clean up completed tasks
        self._cleanup_completed_tasks()
    
    async def _load_personalization_task(self, phone_number: str) -> None:
        """Background task to load personalization"""
        try:
            logger.info(f"Starting background personalization load for {phone_number}")
            
            # Get current session
            session = await self.session_manager.get_session(phone_number)
            
            # Check if already loaded
            if session.get("personalization_loaded"):
                logger.debug(f"Personalization already loaded for {phone_number}")
                return
            
            # Load personalization
            updated_session = await self.session_manager._load_personalization(phone_number, session)
            
            logger.info(f"Background personalization completed for {phone_number}")
            
        except asyncio.CancelledError:
            logger.debug(f"Background personalization cancelled for {phone_number}")
            raise
        except Exception as e:
            logger.error(f"Error in background personalization for {phone_number}: {e}")
    
    def _cleanup_completed_tasks(self) -> None:
        """Remove completed tasks from tracking"""
        completed = [phone for phone, task in self._tasks.items() if task.done()]
        for phone in completed:
            del self._tasks[phone]
    
    async def wait_for_completion(self, phone_number: str, timeout: float = 5.0) -> bool:
        """Wait for personalization to complete with timeout"""
        if phone_number not in self._tasks:
            return True  # No task running
        
        task = self._tasks[phone_number]
        if task.done():
            return True
        
        try:
            await asyncio.wait_for(task, timeout=timeout)
            return True
        except asyncio.TimeoutError:
            logger.warning(f"Personalization loading timed out for {phone_number}")
            return False
        except Exception as e:
            logger.error(f"Error waiting for personalization: {e}")
            return False
    
    def is_loading(self, phone_number: str) -> bool:
        """Check if personalization is currently loading"""
        task = self._tasks.get(phone_number)
        return task is not None and not task.done()
    
    def cancel_all(self) -> None:
        """Cancel all background tasks"""
        for task in self._tasks.values():
            if not task.done():
                task.cancel()
        self._tasks.clear()


# Example usage in session manager:
"""
# In SessionManager.__init__:
self.personalization_loader = AsyncPersonalizationLoader(self)

# When creating a new session:
session = self._create_new_session(phone_number)
await self.save_session(phone_number, session)

# Start loading personalization in background
await self.personalization_loader.load_in_background(phone_number)

# Later, when user needs personalization data:
if self.personalization_loader.is_loading(phone_number):
    # Optionally wait for completion
    completed = await self.personalization_loader.wait_for_completion(phone_number, timeout=2.0)
    if not completed:
        logger.warning("Personalization still loading, proceeding without it")
"""