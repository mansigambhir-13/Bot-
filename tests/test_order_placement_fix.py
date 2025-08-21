#!/usr/bin/env python3
"""
Test script to verify order placement fix
"""

import asyncio
import os
import sys
import json
import logging
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test_order_placement():
    """Test order placement with proper session data"""
    from src.mcp.clothing_mcp_client import ClothingMCPClient
    from src.core.session_manager import SessionManager
    import redis.asyncio as redis
    
    print("Testing Order Placement Fix...")
    print("=" * 60)
    
    # Setup Redis and session manager
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
    session_manager = SessionManager(redis_client)
    
    phone_number = "+918810757656"
    
    # Create a test session with selected item
    test_session = {
        "phone_number": phone_number,
        "user_details": {
            "name": "Test User"
        },
        "browsing_state": {
            "selected_item": {
                "sku": "TSH001",
                "name": "Classic Cotton T-Shirt",
                "price": 29.99,
                "category": "tshirt",
                "main_image_url": "https://example.com/tsh001.jpg"
            }
        },
        "conversation_flow_state": "item_selected"
    }
    
    # Save test session
    await session_manager.create_session(phone_number, test_session)
    print("✓ Test session created with selected item")
    
    # Initialize MCP client
    client = ClothingMCPClient()
    
    try:
        await client.initialize()
        print("✓ MCP client initialized")
        
        # Test order placement query
        print("\nTesting order placement query...")
        result = await client.process_query(
            query="yes small size and address is delhi",
            phone_number=phone_number,
            uploaded_images=[]
        )
        
        print(f"\nResponse: {result.get('text', 'No response')}")
        
        # Check if order was placed
        updated_session = await session_manager.get_session(phone_number)
        if updated_session.get('last_order'):
            print("\n✓ Order placed successfully!")
            print(f"Order ID: {updated_session['last_order'].get('order_id')}")
            print(f"Total Amount: ₹{updated_session['last_order'].get('total_amount')}")
        else:
            print("\n✗ Order not placed - check logs for errors")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.cleanup()
        await redis_client.close()
        print("\n✓ Cleanup complete")

async def test_without_selected_item():
    """Test order placement without selected item"""
    print("\n" + "=" * 60)
    print("Testing order placement without selected item...")
    print("=" * 60)
    
    from src.mcp.clothing_mcp_client import ClothingMCPClient
    
    client = ClothingMCPClient()
    phone_number = "+918810757657"  # Different number
    
    try:
        await client.initialize()
        
        # Try to place order without selected item
        result = await client.process_query(
            query="I want to order small size to mumbai",
            phone_number=phone_number,
            uploaded_images=[]
        )
        
        print(f"\nResponse: {result.get('text', 'No response')}")
        
        if "select" in result.get('text', '').lower():
            print("✓ Correctly asked to select item first")
        else:
            print("✗ Should have asked to select item first")
            
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        await client.cleanup()

if __name__ == "__main__":
    print("Order Placement Fix Test")
    print("=" * 60)
    
    # Run tests
    asyncio.run(test_order_placement())
    asyncio.run(test_without_selected_item())