"""
OpenAI Client Manager
Manages shared OpenAI client instances to reduce initialization overhead
"""
import os
import logging
from typing import Optional, List
import openai
from openai import AsyncAzureOpenAI, AzureOpenAI
from threading import Lock
import asyncio

logger = logging.getLogger(__name__)


class OpenAIManager:
    """Manages pooled OpenAI client instances"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        self.api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
        self.deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1")
        self.pool_size = int(os.getenv("OPENAI_POOL_SIZE", "3"))
        self.use_shared = os.getenv("USE_SHARED_OPENAI_CLIENT", "true").lower() == "true"
        self.is_azure = bool(self.azure_endpoint)
        
        self._sync_clients: List = []  # Can be OpenAI or AzureOpenAI
        self._async_clients: List = []  # Can be AsyncOpenAI or AsyncAzureOpenAI
        self._sync_index = 0
        self._async_index = 0
        self._lock = Lock()
        
        self._stats = {
            "sync_requests": 0,
            "async_requests": 0,
            "pool_size": self.pool_size,
            "shared_enabled": self.use_shared
        }
        
        # Initialize pools
        self._initialize_pools()
        
    def _initialize_pools(self):
        """Initialize client pools"""
        if not self.use_shared:
            logger.info("Shared OpenAI clients disabled")
            return
            
        logger.info(f"Initializing OpenAI client pools (size: {self.pool_size})")
        
        for i in range(self.pool_size):
            if self.is_azure:
                # Create Azure sync clients
                sync_client = AzureOpenAI(
                    api_key=self.api_key,
                    azure_endpoint=self.azure_endpoint,
                    api_version=self.api_version
                )
                self._sync_clients.append(sync_client)
                
                # Create Azure async clients
                async_client = AsyncAzureOpenAI(
                    api_key=self.api_key,
                    azure_endpoint=self.azure_endpoint,
                    api_version=self.api_version
                )
                self._async_clients.append(async_client)
            else:
                # Create standard OpenAI clients
                sync_client = openai.OpenAI(api_key=self.api_key)
                self._sync_clients.append(sync_client)
                
                async_client = openai.AsyncOpenAI(api_key=self.api_key)
                self._async_clients.append(async_client)
            
        logger.info(f"Created {len(self._sync_clients)} sync and {len(self._async_clients)} async OpenAI clients")
        
    def get_sync_client(self):
        """Get a sync OpenAI client (round-robin from pool)"""
        if not self.use_shared or not self._sync_clients:
            # Return new instance if sharing disabled
            if self.is_azure:
                return AzureOpenAI(
                    api_key=self.api_key,
                    azure_endpoint=self.azure_endpoint,
                    api_version=self.api_version
                )
            else:
                return openai.OpenAI(api_key=self.api_key)
            
        with self._lock:
            client = self._sync_clients[self._sync_index]
            self._sync_index = (self._sync_index + 1) % len(self._sync_clients)
            self._stats["sync_requests"] += 1
            
        return client
        
    def get_async_client(self):
        """Get an async OpenAI client (round-robin from pool)"""
        if not self.use_shared or not self._async_clients:
            # Return new instance if sharing disabled
            if self.is_azure:
                return AsyncAzureOpenAI(
                    api_key=self.api_key,
                    azure_endpoint=self.azure_endpoint,
                    api_version=self.api_version
                )
            else:
                return openai.AsyncOpenAI(api_key=self.api_key)
            
        with self._lock:
            client = self._async_clients[self._async_index]
            self._async_index = (self._async_index + 1) % len(self._async_clients)
            self._stats["async_requests"] += 1
            
        return client
        
    def get_stats(self) -> dict:
        """Get usage statistics"""
        return self._stats.copy()
        
    async def warm_clients(self):
        """Warm up all clients with minimal requests"""
        if not self.use_shared:
            return
            
        logger.info("Warming OpenAI clients...")
        
        # Warm async clients
        tasks = []
        for client in self._async_clients:
            tasks.append(self._warm_async_client(client))
            
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        success_count = sum(1 for r in results if r is True)
        logger.info(f"Warmed {success_count}/{len(self._async_clients)} async clients")
        
        # Warm sync clients in background (non-blocking)
        for client in self._sync_clients:
            asyncio.create_task(self._warm_sync_client_async(client))
            
    async def _warm_async_client(self, client) -> bool:
        """Warm a single async client"""
        try:
            model = self.deployment_name if self.is_azure else "gpt-3.5-turbo"
            response = await client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "ping"}],
                max_completion_tokens=10
            )
            return bool(response.choices[0].message.content)
        except Exception as e:
            logger.warning(f"Failed to warm async client: {e}")
            return False
            
    async def _warm_sync_client_async(self, client):
        """Warm a sync client in async context"""
        try:
            # Run sync operation in thread pool
            loop = asyncio.get_event_loop()
            model = self.deployment_name if self.is_azure else "gpt-3.5-turbo"
            await loop.run_in_executor(
                None,
                lambda: client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": "ping"}],
                    max_completion_tokens=10
                )
            )
        except Exception as e:
            logger.warning(f"Failed to warm sync client: {e}")


# Singleton instance
_manager_instance: Optional[OpenAIManager] = None
_manager_lock = Lock()


def get_openai_manager() -> OpenAIManager:
    """Get or create the OpenAI manager singleton"""
    global _manager_instance
    
    with _manager_lock:
        if _manager_instance is None:
            _manager_instance = OpenAIManager()
    
    return _manager_instance