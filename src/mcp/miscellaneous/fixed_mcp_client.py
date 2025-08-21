#!/usr/bin/env python3
"""
Fixed MCP Client with proper initialization
"""

import os
import sys
import asyncio
import json
from typing import Optional, Dict, Any, List
from contextlib import AsyncExitStack
import logging

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextContent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FixedMCPClient:
    def __init__(self, phone_number: str):
        self.phone_number = phone_number
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self.available_tools = []
        self.server_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "clothing_tryon_server.py"
        )
        
    async def connect(self):
        """Connect to MCP server with proper initialization"""
        logger.info("Connecting to MCP server...")
        
        if not os.path.exists(self.server_path):
            raise FileNotFoundError(f"Server script not found: {self.server_path}")
        
        # Create server parameters
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        env['PYTHONUTF8'] = '1'
        
        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-u", self.server_path],
            env=env
        )
        
        try:
            # Create stdio transport
            stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            
            self.stdio, self.write = stdio_transport
            
            # Create client session with initialization options
            self.session = ClientSession(self.stdio, self.write)
            await self.exit_stack.enter_async_context(self.session)
            
            # Initialize session (MCP library doesn't accept parameters)
            await self.session.initialize()
            logger.info("Session initialized successfully!")
            
            # Get available tools
            response = await self.session.list_tools()
            self.available_tools = response.tools
            
            logger.info(f"Connected! Found {len(self.available_tools)} tools:")
            for tool in self.available_tools:
                logger.info(f"  - {tool.name}")
                
        except Exception as e:
            logger.error(f"Failed to connect: {e}", exc_info=True)
            await self.cleanup()
            raise
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Call a specific tool"""
        if not self.session:
            raise RuntimeError("Not connected to MCP server")
        
        logger.info(f"Calling tool: {tool_name}")
        
        try:
            result = await self.session.call_tool(tool_name, arguments)
            
            # Extract content from result
            if hasattr(result, 'content'):
                content = result.content
                if isinstance(content, list) and len(content) > 0:
                    if hasattr(content[0], 'text'):
                        return json.loads(content[0].text)
                    else:
                        return content[0]
                elif hasattr(content, 'text'):
                    return json.loads(content.text)
                else:
                    return content
            else:
                return result
                
        except Exception as e:
            logger.error(f"Tool execution failed: {e}", exc_info=True)
            raise
    
    async def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up MCP client...")
        await self.exit_stack.aclose()
        logger.info("Cleanup complete")


async def test_fixed_client():
    """Test the fixed MCP client"""
    client = FixedMCPClient("+1234567890")
    
    try:
        # Connect to server
        await client.connect()
        
        # Test session update
        print("\nTesting session update...")
        result = await client.call_tool(
            "update_session",
            {
                "phone_number": "+1234567890",
                "updates": {
                    "test": "Fixed client test"
                }
            }
        )
        print(f"Result: {json.dumps(result, indent=2)}")
        
    except Exception as e:
        print(f"Error: {e}")
        
    finally:
        await client.cleanup()


if __name__ == "__main__":
    asyncio.run(test_fixed_client())