#!/usr/bin/env python3
"""
Simple test script for the get_beauty_product MCP tool
"""

import asyncio
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

async def test_beauty_tool():
    """Test the get_beauty_product tool directly"""
    
    try:
        # Import the MCP server module
        from src.mcp.clothing_tryon_server import get_beauty_product
        
        print("Testing get_beauty_product tool...")
        
        # Test with no filters
        print("\n1. Testing with no filters:")
        result = await get_beauty_product()
        print(f"Result: {result}")
        
        # Test with category filter
        print("\n2. Testing with category='foundation':")
        result = await get_beauty_product(category="foundation")
        print(f"Result: {result}")
        
        # Test with brand filter
        print("\n3. Testing with brand='Lakme':")
        result = await get_beauty_product(brand="Lakme")
        print(f"Result: {result}")
        
        # Test with price filter
        print("\n4. Testing with max_price=500:")
        result = await get_beauty_product(max_price=500)
        print(f"Result: {result}")
        
        print("\n✓ All tests completed!")
        
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_beauty_tool())
    if success:
        print("✓ Beauty tool test passed!")
    else:
        print("✗ Beauty tool test failed!")
        sys.exit(1)