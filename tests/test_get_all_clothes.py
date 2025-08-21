#!/usr/bin/env python3
"""
Test script for the get_cloth_product tool
"""

import os
import sys
import asyncio
import json

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.mcp.miscellaneous.fixed_mcp_client import FixedMCPClient


async def test_get_cloth_product():
    """Test the get_cloth_product tool"""
    client = FixedMCPClient("+1234567890")
    
    try:
        print("Testing get_cloth_product Tool")
        print("="*60)
        
        # Connect to server
        print("\nConnecting to MCP server...")
        await client.connect()
        print("Connected successfully")
        
        # Test 1: Get all clothes
        print("\n1. Getting all clothes with images:")
        print("-"*40)
        result = await client.call_tool(
            "get_cloth_product",
            {}
        )
        
        if result.get('success'):
            print(f"Found {result['count']} items")
            for item in result['clothes']:
                print(f"\n- {item['name']} (SKU: {item['sku']})")
                print(f"  Category: {item['category']}")
                print(f"  Price: ${item['price']}")
                print(f"  Sizes: {', '.join(item.get('available_sizes', []))}")
                print(f"  Colors: {', '.join(item.get('colors', []))}")
                print(f"  Image: {item.get('main_image_url', 'No image')}")
                if 'main_image_path' in item:
                    print(f"  Full path: {item['main_image_path']}")
                    print(f"  Image exists: {item.get('image_exists', False)}")
        else:
            print(f"Error: {result.get('message')}")
        
        # Test 2: Get clothes by category
        print("\n\n2. Getting only t-shirts:")
        print("-"*40)
        result = await client.call_tool(
            "get_cloth_product",
            {
                "category": "tshirt"
            }
        )
        
        if result.get('success'):
            print(f"Found {result['count']} t-shirts")
            for item in result['clothes']:
                print(f"- {item['name']} - ${item['price']}")
        
        # Test 3: Get clothes under specific price
        print("\n\n3. Getting clothes under $50:")
        print("-"*40)
        result = await client.call_tool(
            "get_cloth_product",
            {
                "max_price": 50.0
            }
        )
        
        if result.get('success'):
            print(f"Found {result['count']} items under $50")
            for item in result['clothes']:
                print(f"- {item['name']} - ${item['price']}")
        
        # Test 4: Get clothes without images
        print("\n\n4. Getting clothes without image data:")
        print("-"*40)
        result = await client.call_tool(
            "get_cloth_product",
            {
                "include_images": False
            }
        )
        
        if result.get('success'):
            print(f"Found {result['count']} items")
            for item in result['clothes']:
                print(f"- {item['name']} (has image data: {'main_image_url' in item})")
        
        print("\n" + "="*60)
        print("All tests completed!")
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        await client.cleanup()


if __name__ == "__main__":
    asyncio.run(test_get_cloth_product())