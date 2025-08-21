"""
Wrapper for Mem0 AsyncMemory to handle known issues
"""

import logging
import json
from typing import Optional, Dict, Any, List
from mem0 import AsyncMemory

logger = logging.getLogger(__name__)


class SafeAsyncMemory:
    """Wrapper around Mem0 AsyncMemory that handles known issues"""
    
    def __init__(self, async_memory: AsyncMemory):
        self.async_memory = async_memory
        # Copy necessary attributes
        self.config = async_memory.config
        self.llm = async_memory.llm
        self.embedding_model = async_memory.embedding_model
        self.vector_store = async_memory.vector_store
        if hasattr(async_memory, 'db'):
            self.db = async_memory.db
        if hasattr(async_memory, 'graph'):
            self.graph = async_memory.graph
        if hasattr(async_memory, 'enable_graph'):
            self.enable_graph = async_memory.enable_graph
    
    async def add(self, *args, **kwargs) -> Optional[Dict[str, Any]]:
        """Wrapper around add method that handles the uninitialized variable error"""
        try:
            # Call the original add method
            result = await self.async_memory.add(*args, **kwargs)
            return result
        except UnboundLocalError as e:
            if "new_memories_with_actions" in str(e):
                logger.warning(f"Caught known mem0 bug: {e}. Returning empty result.")
                # Return a valid but empty response
                return {"results": []}
            else:
                # Re-raise if it's a different UnboundLocalError
                raise
        except Exception as e:
            logger.error(f"Error in SafeAsyncMemory.add: {e}")
            raise
    
    async def search(self, *args, **kwargs):
        """Delegate to the original search method"""
        return await self.async_memory.search(*args, **kwargs)
    
    async def get_all(self, *args, **kwargs):
        """Delegate to the original get_all method"""
        return await self.async_memory.get_all(*args, **kwargs)
    
    async def get(self, *args, **kwargs):
        """Delegate to the original get method"""
        return await self.async_memory.get(*args, **kwargs)
    
    async def update(self, *args, **kwargs):
        """Delegate to the original update method"""
        return await self.async_memory.update(*args, **kwargs)
    
    async def delete(self, *args, **kwargs):
        """Delegate to the original delete method"""
        return await self.async_memory.delete(*args, **kwargs)
    
    # Add any other methods that your code uses
    def __getattr__(self, name):
        """Delegate any other method calls to the original async_memory"""
        return getattr(self.async_memory, name)