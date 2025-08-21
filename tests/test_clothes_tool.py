#!/usr/bin/env python3
"""
Simple test for get_cloth_product tool
"""

import os
import sys
import asyncio
import json
from contextlib import AsyncExitStack

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class SimpleTestClient:
    def __init__(self):
        self.session = None
        self.exit_stack = AsyncExitStack()
        self.server_path = os.path.join(project_root, "src", "mcp", "clothing_tryon_server.py")
        
    async def connect(self):
        """Connect to MCP server"""
        print("Connecting to MCP server...")
        
        # Create server parameters
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        env['PYTHONUTF8'] = '1'
        
        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-u", self.server_path],
            env=env
        )
        
        # Create stdio transport
        stdio_transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        
        self.stdio, self.write = stdio_transport
        
        # Create client session
        self.session = ClientSession(self.stdio, self.write)
        await self.exit_stack.enter_async_context(self.session)
        
        # Initialize session
        await self.session.initialize()
        print("Connected successfully!")
        
        # List tools
        response = await self.session.list_tools()
        print(f"Available tools: {len(response.tools)}")
        for tool in response.tools:
            print(f"  - {tool.name}")
    
    async def call_tool(self, tool_name, arguments):
        """Call a tool"""
        result = await self.session.call_tool(tool_name, arguments)
        
        # Extract content
        if hasattr(result, 'content'):
            content = result.content
            if isinstance(content, list) and len(content) > 0:
                if hasattr(content[0], 'text'):
                    return json.loads(content[0].text)
            elif hasattr(content, 'text'):
                return json.loads(content.text)
        return result
    
    async def cleanup(self):
        """Clean up"""
        await self.exit_stack.aclose()


async def main():
    """Test the get_cloth_product tool"""
    client = SimpleTestClient()
    
    try:
        await client.connect()
        
        print("\n" + "="*60)
        print("Testing get_cloth_product Tool")
        print("="*60)
        
        # Test 1: Get all clothes
        print("\n1. Getting all clothes:")
        result = await client.call_tool("get_cloth_product", {})
        
        if result.get('success'):
            print(f"\nFound {result['count']} items:")
            for item in result['clothes']:
                print(f"\n- {item['name']} (SKU: {item['sku']})")
                print(f"  Price: ${item['price']}")
                print(f"  Category: {item['category']}")
                print(f"  Image: {item.get('main_image_url', 'No image')}")
                if 'image_exists' in item:
                    print(f"  Image file exists: {item['image_exists']}")
        else:
            print(f"Error: {result.get('message')}")
        
        # Test 2: Filter by category
        print("\n\n2. Getting only t-shirts:")
        result = await client.call_tool("get_cloth_product", {"category": "tshirt"})
        
        if result.get('success'):
            print(f"Found {result['count']} t-shirts")
            for item in result['clothes']:
                print(f"- {item['name']} - ${item['price']}")
        
        # Test 3: Filter by price
        print("\n\n3. Getting items under $50:")
        result = await client.call_tool("get_cloth_product", {"max_price": 50.0})
        
        if result.get('success'):
            print(f"Found {result['count']} items under $50")
            for item in result['clothes']:
                print(f"- {item['name']} - ${item['price']}")
        
        print("\n" + "="*60)
        print("Test completed!")
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        await client.cleanup()


if __name__ == "__main__":
    asyncio.run(main())