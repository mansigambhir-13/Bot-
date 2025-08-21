#!/usr/bin/env python3
"""
Test client for Clothing Try-On MCP Server
"""

import os
import sys
import asyncio
import json
from contextlib import AsyncExitStack
import logging

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ClothingMCPClient:
    def __init__(self):
        self.session = None
        self.exit_stack = AsyncExitStack()
        self.available_tools = []
        
    async def connect(self):
        """Connect to MCP server"""
        logger.info("Connecting to Clothing Try-On MCP server...")
        
        # Get the server script path
        server_script = os.path.join(
            os.path.dirname(__file__),
            "clothing_tryon_server.py"
        )
        
        if not os.path.exists(server_script):
            raise FileNotFoundError(f"Server script not found: {server_script}")
        
        # Create server parameters
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        env['PYTHONUTF8'] = '1'
        
        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-u", server_script],
            env=env
        )
        
        try:
            # Create stdio transport
            stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            
            self.stdio, self.write = stdio_transport
            
            # Create client session
            self.session = await self.exit_stack.enter_async_context(
                ClientSession(self.stdio, self.write)
            )
            
            # Initialize session
            await self.session.initialize()
            logger.info("Session initialized successfully!")
            
            # Get available tools
            response = await self.session.list_tools()
            self.available_tools = response.tools
            
            logger.info(f"Connected! Found {len(self.available_tools)} tools:")
            for tool in self.available_tools:
                logger.info(f"  - {tool.name}: {tool.description}")
                
        except Exception as e:
            logger.error(f"Failed to connect: {e}", exc_info=True)
            await self.cleanup()
            raise
    
    async def call_tool(self, tool_name, arguments):
        """Call a specific tool"""
        if not self.session:
            raise RuntimeError("Not connected to MCP server")
        
        logger.info(f"Calling tool: {tool_name}")
        logger.info(f"Arguments: {json.dumps(arguments, indent=2)}")
        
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


async def test_clothing_server():
    """Test the clothing try-on server"""
    client = ClothingMCPClient()
    
    try:
        # Connect to server
        await client.connect()
        
        print("\n" + "="*60)
        print("TESTING CLOTHING TRY-ON MCP SERVER")
        print("="*60)
        
        # Test 1: Update Session
        print("\n1. Testing update_session tool...")
        session_result = await client.call_tool(
            "update_session",
            {
                "phone_number": "+1234567890",
                "updates": {
                    "user_name": "Test User",
                    "preferences": {
                        "size": "M",
                        "colors": ["blue", "black"]
                    }
                }
            }
        )
        print(f"Result: {json.dumps(session_result, indent=2)}")
        
        # Test 2: Virtual Try-On
        print("\n2. Testing virtual_tryon tool...")
        tryon_result = await client.call_tool(
            "virtual_tryon",
            {
                "user_phone": "+1234567890",
                "user_image_url": "https://example.com/user_photo.jpg",
                "product_image_url": "https://example.com/tshirt.jpg",
                "category": "tshirt",
                "product_sku": "TSH001"
            }
        )
        print(f"Result: {json.dumps(tryon_result, indent=2)}")
        
        # Test 3: Place Order
        print("\n3. Testing place_order tool...")
        order_result = await client.call_tool(
            "place_order",
            {
                "phone_number": "+1234567890",
                "items": [
                    {
                        "sku": "TSH001",
                        "name": "Blue T-Shirt",
                        "quantity": 2,
                        "size": "M",
                        "color": "Blue",
                        "price": 29.99
                    },
                    {
                        "sku": "JNS001",
                        "name": "Black Jeans",
                        "quantity": 1,
                        "size": "32",
                        "color": "Black",
                        "price": 79.99
                    }
                ],
                "delivery_address": "123 Main St, City, State 12345",
                "contact_info": {
                    "name": "Test User",
                    "phone": "+1234567890",
                    "email": "test@example.com"
                },
                "notes": "Please deliver after 5 PM"
            }
        )
        print(f"Result: {json.dumps(order_result, indent=2)}")
        
        print("\n" + "="*60)
        print("All tests completed!")
        print("="*60)
        
    except Exception as e:
        print(f"\nError during testing: {e}")
        
    finally:
        await client.cleanup()


if __name__ == "__main__":
    asyncio.run(test_clothing_server())