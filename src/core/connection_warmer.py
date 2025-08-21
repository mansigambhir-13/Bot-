"""
Connection Warmer Service
Keeps MCP and OpenAI connections warm to reduce cold start latency
"""
import asyncio
import time
import logging
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import os
import openai
from openai import AsyncAzureOpenAI
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)


class ConnectionWarmer:
    """Manages connection warming and keep-alive for external services"""
    
    def __init__(self, mcp_pool=None):
        self.mcp_pool = mcp_pool
        
        # Use Azure OpenAI
        api_key = os.getenv("OPENAI_API_KEY")
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
        
        if azure_endpoint:
            # Azure OpenAI
            self.openai_client = AsyncAzureOpenAI(
                api_key=api_key,
                azure_endpoint=azure_endpoint,
                api_version=api_version
            )
            self.deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1")
            self.is_azure = True
        else:
            # Standard OpenAI (fallback)
            self.openai_client = openai.AsyncOpenAI(api_key=api_key)
            self.deployment_name = "gpt-3.5-turbo"
            self.is_azure = False
        self.enabled = os.getenv("ENABLE_CONNECTION_WARMING", "true").lower() == "true"
        self.warm_count = int(os.getenv("WARM_CONNECTION_COUNT", "2"))
        self.keep_alive_interval = int(os.getenv("KEEP_ALIVE_INTERVAL", "30"))
        
        self._warming_stats = {
            "mcp_connections_warmed": 0,
            "openai_warmed": False,
            "last_keep_alive": None,
            "errors": []
        }
        self._keep_alive_task = None
        self._running = False
        
    async def start(self):
        """Start the connection warmer"""
        if not self.enabled:
            logger.info("Connection warming is disabled")
            return
            
        logger.info("Starting connection warmer service...")
        self._running = True
        
        # Initial warming
        await self._warm_connections()
        
        # Start keep-alive task
        self._keep_alive_task = asyncio.create_task(self._keep_alive_loop())
        
    async def stop(self):
        """Stop the connection warmer"""
        logger.info("Stopping connection warmer service...")
        self._running = False
        
        if self._keep_alive_task:
            self._keep_alive_task.cancel()
            try:
                await self._keep_alive_task
            except asyncio.CancelledError:
                pass
                
    async def _warm_connections(self):
        """Warm up all connections"""
        start_time = time.time()
        
        # Warm MCP connections
        if self.mcp_pool:
            await self._warm_mcp_connections()
            
        # Warm OpenAI connection
        await self._warm_openai_connection()
        
        duration = time.time() - start_time
        logger.info(f"Connection warming completed in {duration:.2f}s")
        
    async def _warm_mcp_connections(self):
        """Pre-create MCP connections"""
        try:
            logger.info(f"Warming {self.warm_count} MCP connections...")
            
            # Pre-create connections
            warmed = 0
            for i in range(self.warm_count):
                try:
                    # The pool will create connections with _warm_{i} naming
                    # We don't need to do anything here since pool.initialize() already calls _pre_warm_connections
                    # Just verify the connection exists
                    warm_phone = f"_warm_{i}"
                    if warm_phone in self.mcp_pool.connections:
                        warmed += 1
                        logger.debug(f"Verified warmed MCP connection {warm_phone}")
                    else:
                        logger.warning(f"Expected warmed connection {warm_phone} not found")
                        
                except Exception as e:
                    logger.warning(f"Failed to warm MCP connection {i}: {e}")
                    self._warming_stats["errors"].append({
                        "service": "mcp",
                        "error": str(e),
                        "time": datetime.now().isoformat()
                    })
                    
            self._warming_stats["mcp_connections_warmed"] = warmed
            logger.info(f"Successfully warmed {warmed} MCP connections")
            
        except Exception as e:
            logger.error(f"Error warming MCP connections: {e}")
            
    async def _warm_openai_connection(self):
        """Warm up OpenAI API connection"""
        try:
            logger.info("Warming OpenAI connection...")
            
            # Send a minimal request to warm the connection
            response = await self.openai_client.chat.completions.create(
                model=self.deployment_name,
                messages=[
                    {"role": "system", "content": "Respond with 'ok'"},
                    {"role": "user", "content": "ping"}
                ],
                max_completion_tokens=10
            )
            
            if response.choices[0].message.content:
                self._warming_stats["openai_warmed"] = True
                logger.info("OpenAI connection warmed successfully")
            
        except Exception as e:
            logger.warning(f"Failed to warm OpenAI connection: {e}")
            self._warming_stats["errors"].append({
                "service": "openai",
                "error": str(e),
                "time": datetime.now().isoformat()
            })
            
    async def _keep_alive_loop(self):
        """Periodically ping services to keep connections alive"""
        logger.info(f"Keep-alive loop started (interval: {self.keep_alive_interval}s)")
        
        while self._running:
            try:
                await asyncio.sleep(self.keep_alive_interval)
                
                if not self._running:
                    break
                    
                await self._send_keep_alive_pings()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in keep-alive loop: {e}")
                
    async def _send_keep_alive_pings(self):
        """Send keep-alive pings to all services"""
        start_time = time.time()
        logger.debug("Sending keep-alive pings...")
        
        tasks = []
        
        # Ping MCP connections
        if self.mcp_pool:
            for conn_id, client in self.mcp_pool.connections.items():
                if client and hasattr(client, 'initialized') and client.initialized:
                    tasks.append(self._ping_mcp_connection(conn_id, client))
                    
        # Ping OpenAI
        tasks.append(self._ping_openai())
        
        # Execute all pings concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count successes
        success_count = sum(1 for r in results if r is True)
        
        duration = time.time() - start_time
        self._warming_stats["last_keep_alive"] = datetime.now().isoformat()
        
        logger.debug(f"Keep-alive pings completed: {success_count}/{len(tasks)} successful in {duration:.2f}s")
        
    async def _ping_mcp_connection(self, conn_id: str, client) -> bool:
        """Ping a single MCP connection"""
        try:
            # Use a lightweight operation
            await asyncio.wait_for(
                client.call_tool("get_cloth_product", {"max_results": 1}),
                timeout=5.0
            )
            return True
        except Exception as e:
            logger.debug(f"MCP ping failed for {conn_id}: {e}")
            return False
            
    async def _ping_openai(self) -> bool:
        """Ping OpenAI API"""
        try:
            await asyncio.wait_for(
                self.openai_client.chat.completions.create(
                    model=self.deployment_name,
                    messages=[{"role": "user", "content": "ping"}],
                    max_completion_tokens=10
                ),
                timeout=5.0
            )
            return True
        except Exception as e:
            logger.debug(f"OpenAI ping failed: {e}")
            return False
            
    def get_stats(self) -> Dict:
        """Get warming statistics"""
        return {
            "enabled": self.enabled,
            "stats": self._warming_stats,
            "config": {
                "warm_count": self.warm_count,
                "keep_alive_interval": self.keep_alive_interval
            }
        }


# Singleton instance
_warmer_instance: Optional[ConnectionWarmer] = None


async def get_connection_warmer(mcp_pool=None) -> ConnectionWarmer:
    """Get or create the connection warmer singleton"""
    global _warmer_instance
    if _warmer_instance is None:
        _warmer_instance = ConnectionWarmer(mcp_pool)
    elif mcp_pool and _warmer_instance.mcp_pool is None:
        # Update MCP pool if provided
        _warmer_instance.mcp_pool = mcp_pool
    return _warmer_instance