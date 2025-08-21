#!/usr/bin/env python3
"""
Test script to verify MCP client initialization works correctly
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.mcp.clothing_mcp_client import ClothingMCPClient
import structlog

logger = structlog.get_logger()


async def test_initialization():
    """Test MCP client initialization"""
    client = ClothingMCPClient()
    
    try:
        print("Testing MCP client initialization...")
        await client.initialize()
        print("✓ MCP client initialized successfully!")
        
        # Test if we can access available tools
        if client.available_tools:
            print(f"✓ Found {len(client.available_tools)} tools:")
            for tool in client.available_tools:
                print(f"  - {tool.name}")
        else:
            print("✗ No tools found")
        
        # Clean up
        await client.cleanup()
        print("✓ Cleanup successful")
        
    except Exception as e:
        print(f"✗ Error during initialization: {e}")
        import traceback
        traceback.print_exc()
        
        # Try to clean up even on error
        try:
            await client.cleanup()
        except:
            pass


if __name__ == "__main__":
    asyncio.run(test_initialization())