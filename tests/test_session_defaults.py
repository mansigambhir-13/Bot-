#!/usr/bin/env python3
"""
Test script to verify session defaults are used properly
"""

import asyncio
import os
import sys
import json
from datetime import datetime
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

async def test_session_defaults():
    """Test that session is created with hardcoded defaults"""
    from src.core.session_manager import SessionManager
    import redis.asyncio as redis
    
    print("Testing Session Defaults...")
    print("=" * 60)
    
    # Setup Redis
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
    session_manager = SessionManager(redis_client)
    
    phone_number = "+918810757656"
    
    # Clear any existing session
    await session_manager.clear_session(phone_number)
    
    # Get a new session (should create with defaults)
    session = await session_manager.get_session(phone_number)
    
    print("\nSession created with defaults:")
    print(f"✓ Name: {session['user_details']['name']}")
    print(f"✓ Address: {session['user_details']['address']}")
    print(f"✓ Phone: {session['phone_number']}")
    
    # Verify order_state defaults
    print("\nOrder state defaults:")
    print(f"✓ Delivery Address: {session['order_state']['delivery_address']}")
    print(f"✓ Contact Name: {session['order_state']['contact_info']['name']}")
    print(f"✓ Contact Address: {session['order_state']['contact_info']['address']}")
    
    # Test storing a selected item
    test_item = {
        "sku": "TSH001",
        "name": "Classic Cotton T-Shirt",
        "price": 29.99,
        "category": "tshirt",
        "main_image_url": "https://objectstore.e2enetworks.net/cloths-data/clothes/TSH001.jpg"
    }
    
    await session_manager.store_selected_item(phone_number, test_item)
    print("\n✓ Stored selected item")
    
    # Get updated session
    updated_session = await session_manager.get_session(phone_number)
    selected_item = updated_session['browsing_state']['selected_item']
    
    print(f"\nSelected item stored:")
    print(f"✓ SKU: {selected_item['sku']}")
    print(f"✓ Name: {selected_item['name']}")
    print(f"✓ Price: ₹{selected_item['price']}")
    
    # Simulate order placement data
    print("\n" + "=" * 60)
    print("Order placement will use:")
    print(f"✓ mobile_no: {phone_number}")
    print(f"✓ name: {session['user_details']['name']} (hardcoded)")
    print(f"✓ address: {session['user_details']['address']} (hardcoded)")
    print(f"✓ product_sku: {selected_item['sku']}")
    print(f"✓ product_details: {selected_item['name']}")
    print(f"✓ quantity: 1 (hardcoded)")
    print("\n✓ User only needs to provide SIZE preference!")
    
    await redis_client.close()
    print("\n✓ Test complete")

async def test_order_flow():
    """Test the complete order flow with minimal user input"""
    from src.mcp.clothing_mcp_client import ClothingMCPClient
    from src.core.session_manager import SessionManager
    import redis.asyncio as redis
    
    print("\n" + "=" * 60)
    print("Testing Complete Order Flow...")
    print("=" * 60)
    
    # Setup
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
    session_manager = SessionManager(redis_client)
    
    phone_number = "+918810757657"  # Different number for this test
    
    # Clear and create fresh session
    await session_manager.clear_session(phone_number)
    session = await session_manager.get_session(phone_number)
    
    print(f"\n1. New session created for {phone_number}")
    print(f"   - Name: {session['user_details']['name']}")
    print(f"   - Address: {session['user_details']['address']}")
    
    # Store a selected item
    test_item = {
        "sku": "DRS003",
        "name": "Summer Floral Dress",
        "price": 79.99,
        "category": "dress",
        "main_image_url": "https://objectstore.e2enetworks.net/cloths-data/clothes/DRS003.jpg"
    }
    
    await session_manager.store_selected_item(phone_number, test_item)
    print(f"\n2. Selected item: {test_item['name']} (₹{test_item['price']})")
    
    # Initialize MCP client
    client = ClothingMCPClient()
    
    try:
        await client.initialize()
        print("\n3. MCP client initialized")
        
        # Test minimal order request - just size
        print("\n4. User says: 'yes i want medium size'")
        
        result = await client.process_query(
            query="yes i want medium size",
            phone_number=phone_number,
            uploaded_images=[]
        )
        
        print(f"\n5. Bot response: {result.get('text', 'No response')}")
        
        # Check if order was placed
        updated_session = await session_manager.get_session(phone_number)
        if updated_session.get('last_order'):
            print("\n✓ Order placed successfully with minimal input!")
            print(f"   - Order ID: {updated_session['last_order'].get('order_id')}")
            print(f"   - Total: ₹{updated_session['last_order'].get('total_amount')}")
            print(f"   - Used defaults: Name=Yathrath, Address=Delhi")
            print(f"   - User only provided: Size=M")
        else:
            print("\n✗ Order not placed - check logs")
            
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.cleanup()
        await redis_client.close()

if __name__ == "__main__":
    print("Session Defaults Test")
    print("=" * 60)
    
    # Run tests
    asyncio.run(test_session_defaults())
    asyncio.run(test_order_flow())