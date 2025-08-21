import asyncio
from typing import Dict, Optional, List
from contextlib import asynccontextmanager
import structlog
import time
import os

from src.mcp.clothing_mcp_client import ClothingMCPClient


logger = structlog.get_logger()


class MCPClientConnection:
    """Wrapper for MCP client connection"""
    
    def __init__(self, client: ClothingMCPClient, phone_number: str):
        self.client = client
        self.phone_number = phone_number
        self.in_use = False
        self.last_used = asyncio.get_event_loop().time()
        self.created_at = time.time()
        self.request_count = 0


class MCPClientPool:
    """Connection pool for MCP clients"""
    
    def __init__(self, max_connections: int = 5):
        self.max_connections = max_connections
        self.connections: Dict[str, MCPClientConnection] = {}
        self.lock = asyncio.Lock()
        self._closed = False
    
    async def initialize(self):
        """Initialize the pool"""
        logger.info("MCP client pool initialized", max_connections=self.max_connections)
        
        # Pre-warm connections if enabled
        warm_count = int(os.getenv("WARM_CONNECTION_COUNT", "0"))
        if warm_count > 0:
            await self._pre_warm_connections(warm_count)
    
    async def _pre_warm_connections(self, count: int):
        """Pre-create connections for faster initial responses"""
        logger.info(f"Pre-warming {count} MCP connections...")
        
        warm_tasks = []
        for i in range(count):
            phone = f"_warm_{i}"
            warm_tasks.append(self._create_warmed_connection(phone))
        
        results = await asyncio.gather(*warm_tasks, return_exceptions=True)
        successful = sum(1 for r in results if not isinstance(r, Exception))
        
        logger.info(f"Pre-warmed {successful}/{count} connections")
        
        # Log current pool state
        logger.info(f"Connection pool state after warming: {self.get_stats()}")
    
    async def acquire_connection(self, phone_number: str) -> str:
        """Acquire a connection and return its ID (used by warmer)"""
        async with self.lock:
            if phone_number not in self.connections or len(self.connections) < self.max_connections:
                client = ClothingMCPClient()
                await client.initialize()
                
                conn = MCPClientConnection(client, phone_number)
                self.connections[phone_number] = conn
                
                logger.debug("Created connection for warmer", phone=phone_number)
                return f"conn_{phone_number[:8]}"
        
        return None
    
    @asynccontextmanager
    async def get_connection(self, phone_number: str):
        """Get or create a connection for a phone number"""
        connection_start = asyncio.get_event_loop().time()
        was_reused = False
        
        async with self.lock:
            # Log available connections for debugging
            available_phones = [phone for phone, conn in self.connections.items() if not conn.in_use]
            if available_phones:
                logger.debug(f"Available connections: {available_phones} for request from {phone_number}")
            # First, try to find ANY available connection (not phone-specific)
            available_conn = None
            reused_from = None
            
            # Find first available connection
            for conn_phone, conn in self.connections.items():
                if not conn.in_use:
                    available_conn = conn
                    reused_from = conn_phone
                    break
            
            # If we found an available connection, use it
            if available_conn:
                available_conn.in_use = True
                available_conn.last_used = asyncio.get_event_loop().time()
                available_conn.request_count += 1
                was_reused = True
                
                # Update the phone number association
                if reused_from != phone_number:
                    # Move connection to new phone number
                    self.connections.pop(reused_from)
                    self.connections[phone_number] = available_conn
                    available_conn.phone_number = phone_number
                    logger.info(f"Reusing warmed connection from {reused_from} for {phone_number}")
                else:
                    logger.debug("Reusing exact match connection", phone=phone_number)
                
                # Yield with connection info
                client = available_conn.client
                # Add connection metadata
                client._connection_id = f"conn_{phone_number[:8]}"
                client._was_reused = was_reused
                client._acquisition_time_seconds = asyncio.get_event_loop().time() - connection_start
                
                try:
                    yield client
                finally:
                    available_conn.in_use = False
                return
            
            # Create new connection if under limit
            if len(self.connections) < self.max_connections:
                client = ClothingMCPClient()
                await client.initialize()
                
                conn = MCPClientConnection(client, phone_number)
                conn.in_use = True
                self.connections[phone_number] = conn
                
                # Add connection metadata
                client._connection_id = f"conn_{phone_number[:8]}"
                client._was_reused = False
                client._acquisition_time_seconds = asyncio.get_event_loop().time() - connection_start
                
                logger.info("Created new MCP connection", 
                          phone=phone_number,
                          total_connections=len(self.connections))
                
                try:
                    yield client
                finally:
                    conn.in_use = False
                return
            
            # Need to evict an old connection
            try:
                await self._evict_connection()
            except Exception as e:
                logger.warning(f"Error during connection eviction: {e}")
                # Continue anyway - we need to serve the request
            
            # Create new connection after eviction attempt
            client = ClothingMCPClient()
            await client.initialize()
            
            conn = MCPClientConnection(client, phone_number)
            conn.in_use = True
            self.connections[phone_number] = conn
            
            # Add connection metadata
            client._connection_id = f"conn_{phone_number[:8]}"
            client._was_reused = False
            client._acquisition_time_seconds = asyncio.get_event_loop().time() - connection_start
            
            logger.info("Created new MCP connection after eviction", 
                      phone=phone_number,
                      total_connections=len(self.connections))
            
            try:
                yield client
            finally:
                conn.in_use = False
    
    async def _evict_connection(self):
        """Evict the least recently used connection"""
        if not self.connections:
            return
        
        # Find LRU connection that's not in use
        lru_phone = None
        lru_time = float('inf')
        
        for phone, conn in self.connections.items():
            if not conn.in_use and conn.last_used < lru_time:
                lru_time = conn.last_used
                lru_phone = phone
        
        if lru_phone:
            conn = self.connections.pop(lru_phone)
            try:
                await conn.client.close()
            except Exception as e:
                # Handle cleanup errors gracefully, especially for cross-task issues
                if "cancel scope" not in str(e):
                    logger.warning(f"Error closing evicted connection: {e}")
            logger.info("Evicted LRU connection", phone=lru_phone)
    
    async def close_connection(self, phone_number: str):
        """Close a specific connection"""
        async with self.lock:
            if phone_number in self.connections:
                conn = self.connections.pop(phone_number)
                try:
                    await conn.client.close()
                except Exception as e:
                    if "cancel scope" not in str(e):
                        logger.warning(f"Error closing connection: {e}")
                logger.info("Closed connection", phone=phone_number)
    
    async def close(self):
        """Close all connections"""
        if self._closed:
            return
        
        self._closed = True
        
        async with self.lock:
            for phone, conn in self.connections.items():
                try:
                    await conn.client.close()
                except Exception as e:
                    logger.error("Error closing connection", 
                               phone=phone, 
                               error=str(e))
            
            self.connections.clear()
            logger.info("MCP client pool closed")
    
    async def _create_warmed_connection(self, phone_number: str):
        """Create and warm a connection"""
        try:
            async with self.lock:
                # Directly create a connection for warming
                client = ClothingMCPClient()
                await client.initialize()
                
                conn = MCPClientConnection(client, phone_number)
                conn.in_use = False  # Mark as available
                self.connections[phone_number] = conn
                
                logger.info(f"Pre-warmed connection created", 
                           phone=phone_number,
                           total_connections=len(self.connections))
                return True
        except Exception as e:
            logger.error(f"Failed to create warmed connection", phone=phone_number, error=str(e))
            return False
    
    def get_stats(self) -> Dict[str, any]:
        """Get pool statistics"""
        in_use = sum(1 for conn in self.connections.values() if conn.in_use)
        
        # Calculate connection ages
        now = time.time()
        connection_ages = {}
        for phone, conn in self.connections.items():
            age = now - conn.created_at
            connection_ages[phone] = {
                "age_seconds": round(age, 1),
                "request_count": conn.request_count,
                "in_use": conn.in_use
            }
        
        return {
            "total_connections": len(self.connections),
            "in_use": in_use,
            "available": len(self.connections) - in_use,
            "max_connections": self.max_connections,
            "connection_details": connection_ages
        }