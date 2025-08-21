#!/usr/bin/env python3
"""
Bridge for MCP stdio communication in Docker
Handles the communication between the main app and MCP servers running in stdio mode
"""
import asyncio
import json
import sys
import os
import subprocess
from typing import Optional, Dict, Any
import logging
from asyncio import StreamReader, StreamWriter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MCPStdioBridge:
    """Bridge for MCP stdio communication"""
    
    def __init__(self, server_command: list):
        self.server_command = server_command
        self.process: Optional[subprocess.Popen] = None
        self.reader: Optional[StreamReader] = None
        self.writer: Optional[StreamWriter] = None
        
    async def start(self):
        """Start the MCP server process"""
        try:
            # Start the server process
            self.process = await asyncio.create_subprocess_exec(
                *self.server_command,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            logger.info(f"Started MCP server: {' '.join(self.server_command)}")
            
            # Monitor stderr for errors
            asyncio.create_task(self._monitor_stderr())
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to start MCP server: {e}")
            return False
    
    async def _monitor_stderr(self):
        """Monitor stderr for error messages"""
        if self.process and self.process.stderr:
            async for line in self.process.stderr:
                logger.error(f"MCP stderr: {line.decode().strip()}")
    
    async def send_request(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Send a request to the MCP server and get response"""
        if not self.process or not self.process.stdin or not self.process.stdout:
            logger.error("MCP server not running")
            return None
        
        try:
            # Send request
            request_json = json.dumps(request) + '\n'
            self.process.stdin.write(request_json.encode())
            await self.process.stdin.drain()
            
            # Read response
            response_line = await self.process.stdout.readline()
            if response_line:
                return json.loads(response_line.decode())
            
        except Exception as e:
            logger.error(f"Error communicating with MCP server: {e}")
            return None
    
    async def stop(self):
        """Stop the MCP server process"""
        if self.process:
            self.process.terminate()
            await self.process.wait()
            logger.info("MCP server stopped")


class MCPServerManager:
    """Manage multiple MCP servers in Docker"""
    
    def __init__(self):
        self.servers = {}
        
    async def start_server(self, name: str, command: list):
        """Start an MCP server"""
        bridge = MCPStdioBridge(command)
        if await bridge.start():
            self.servers[name] = bridge
            logger.info(f"Started MCP server: {name}")
            return True
        return False
    
    async def send_to_server(self, name: str, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Send request to a specific server"""
        if name not in self.servers:
            logger.error(f"Server {name} not found")
            return None
        
        return await self.servers[name].send_request(request)
    
    async def stop_all(self):
        """Stop all servers"""
        for name, bridge in self.servers.items():
            await bridge.stop()
            logger.info(f"Stopped server: {name}")


async def main():
    """Example usage"""
    manager = MCPServerManager()
    
    # Start clothing MCP server
    await manager.start_server(
        "clothing",
        ["python", "-m", "src.mcp.clothing_tryon_server"]
    )
    
    # Example request
    response = await manager.send_to_server("clothing", {
        "jsonrpc": "2.0",
        "method": "tools/list",
        "id": 1
    })
    
    if response:
        print(f"Response: {json.dumps(response, indent=2)}")
    
    # Cleanup
    await manager.stop_all()


if __name__ == "__main__":
    asyncio.run(main())