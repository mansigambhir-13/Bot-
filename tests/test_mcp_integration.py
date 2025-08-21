#!/usr/bin/env python3
"""
Test script to verify MCP server and client integration
"""

import os
import sys
import asyncio
import json
from datetime import datetime

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.mcp.test_clothing_client import ClothingMCPClient


async def test_integration():
    """Test the complete MCP integration"""
    print("="*60)
    print("MCP INTEGRATION TEST")
    print(f"Time: {datetime.now()}")
    print("="*60)
    
    client = ClothingMCPClient()
    
    try:
        # Connect to server
        print("\n1. Connecting to MCP server...")
        await client.connect()
        print("✓ Connected successfully")
        
        # Test session update
        print("\n2. Testing session update...")
        result = await client.call_tool(
            "update_session",
            {
                "phone_number": "+1234567890",
                "updates": {
                    "test_timestamp": datetime.now().isoformat(),
                    "test_data": "Integration test successful"
                }
            }
        )
        print(f"✓ Session updated: {result.get('message', 'Success')}")
        
        # Test virtual try-on (will use mock service)
        print("\n3. Testing virtual try-on...")
        result = await client.call_tool(
            "virtual_tryon",
            {
                "user_phone": "+1234567890",
                "user_image_url": "https://example.com/user.jpg",
                "product_image_url": "https://example.com/product.jpg",
                "category": "tshirt"
            }
        )
        if result.get('success'):
            print(f"✓ Try-on successful: {result.get('generated_image_url', 'Generated')}")
        else:
            print(f"✗ Try-on failed: {result.get('message', 'Unknown error')}")
        
        # Test order placement
        print("\n4. Testing order placement...")
        result = await client.call_tool(
            "place_order",
            {
                "phone_number": "+1234567890",
                "items": [
                    {
                        "sku": "TEST001",
                        "name": "Test Product",
                        "quantity": 1,
                        "price": 99.99
                    }
                ],
                "delivery_address": "123 Test St",
                "contact_info": {
                    "name": "Test User",
                    "phone": "+1234567890"
                }
            }
        )
        if result.get('success'):
            print(f"✓ Order created: {result.get('order_id', 'Unknown ID')}")
        else:
            print(f"✗ Order failed: {result.get('message', 'Unknown error')}")
        
        print("\n" + "="*60)
        print("ALL TESTS COMPLETED")
        print("="*60)
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        await client.cleanup()
        print("\nCleanup complete")


if __name__ == "__main__":
    asyncio.run(test_integration())