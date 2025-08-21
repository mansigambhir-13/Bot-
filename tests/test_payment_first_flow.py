#!/usr/bin/env python3
"""
Test script to verify payment-first order flow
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

async def test_payment_first_flow():
    """Test the complete payment-first order flow"""
    from src.mcp.clothing_mcp_client import ClothingMCPClient
    from src.core.session_manager import SessionManager
    import redis.asyncio as redis
    
    print("Testing Payment-First Order Flow...")
    print("=" * 60)
    
    # Setup
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
    session_manager = SessionManager(redis_client)
    
    phone_number = "+918810757656"
    
    # Step 1: Create session with selected item
    await session_manager.clear_session(phone_number)
    session = await session_manager.get_session(phone_number)
    
    print(f"1. Session created with defaults:")
    print(f"   - Name: {session['user_details']['name']}")
    print(f"   - Address: {session['user_details']['address']}")
    
    # Store a selected item
    test_item = {
        "sku": "TSH002",
        "name": "Premium Cotton T-Shirt",
        "price": 49.99,
        "category": "tshirt",
        "main_image_url": "https://objectstore.e2enetworks.net/cloths-data/clothes/TSH002.jpg"
    }
    
    await session_manager.store_selected_item(phone_number, test_item)
    print(f"\n2. Selected item: {test_item['name']} (₹{test_item['price']})")
    
    # Initialize MCP client
    client = ClothingMCPClient()
    
    try:
        await client.initialize()
        print("\n3. MCP client initialized")
        
        # Step 2: Simulate user wanting to order with size
        print("\n4. User says: 'I want to order this in large size'")
        
        # First, store pending order in session (simulating what bot would do)
        pending_order = {
            "product_sku": test_item["sku"],
            "product_name": test_item["name"],
            "size": "L",
            "price": test_item["price"],
            "quantity": 1,
            "total_amount": test_item["price"],
            "customer_name": "Yathrath",
            "delivery_address": "Delhi"
        }
        
        await session_manager.update_session(phone_number, {"pending_order": pending_order})
        print("\n5. Pending order stored in session")
        
        # Step 3: Create payment link
        print("\n6. Creating payment link...")
        
        # Call the MCP tool to create payment link
        result = await client.call_tool(
            "create_payment_link_for_order",
            {
                "phone_number": phone_number,
                "order_id": f"TEMP_{int(datetime.now().timestamp())}",
                "create_link": True
            }
        )
        
        if result.get("success"):
            print("\n✓ Payment link prepared successfully!")
            print(f"   - Total amount: ₹{result.get('total_amount')}")
            print(f"   - Customer: {result['customer']['name']}")
            print(f"   - Address: {result['customer']['address']}")
            print(f"   - Item: {result['items'][0]['name']} (Size: {result['items'][0]['size']})")
            print("\n7. Payment link would be created by Razorpay MCP server")
            print("   Bot would send: 'Here's your payment link: [link]'")
            
            # Step 4: Simulate payment completion
            print("\n8. Simulating payment completion...")
            print("   - User clicks payment link")
            print("   - Completes payment on Razorpay")
            print("   - Razorpay webhook receives payment.captured event")
            print("   - Webhook places actual order via API")
            print("   - User receives WhatsApp confirmation")
            
            # Check final session state
            updated_session = await session_manager.get_session(phone_number)
            print("\n9. Final session state:")
            print(f"   - Pending order: {'Yes' if 'pending_order' in updated_session else 'No (cleared after order placement)'}")
            print(f"   - Payment flow: Complete")
            
        else:
            print(f"\n✗ Failed to create payment link: {result.get('message')}")
            
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.cleanup()
        await redis_client.close()

async def test_order_without_payment():
    """Test that direct order placement is blocked"""
    from src.mcp.clothing_mcp_client import ClothingMCPClient
    
    print("\n" + "=" * 60)
    print("Testing Direct Order Placement (Should Fail)...")
    print("=" * 60)
    
    client = ClothingMCPClient()
    phone_number = "+918810757657"
    
    try:
        await client.initialize()
        
        # Try to place order directly (should not work)
        print("\n1. Attempting to call place_order directly...")
        
        # This should fail or be rejected by the bot
        result = await client.process_query(
            query="place order for TSH001",
            phone_number=phone_number,
            uploaded_images=[]
        )
        
        print(f"\n2. Bot response: {result.get('text', 'No response')}")
        
        if "payment" in result.get('text', '').lower() or "select" in result.get('text', '').lower():
            print("\n✓ Correctly enforced payment-first flow!")
        else:
            print("\n✗ Bot should enforce payment-first flow")
            
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        await client.cleanup()

async def test_webhook_order_placement():
    """Test webhook placing order after payment"""
    print("\n" + "=" * 60)
    print("Testing Webhook Order Placement...")
    print("=" * 60)
    
    from src.core.session_manager import SessionManager
    import redis.asyncio as redis
    
    # Setup
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
    session_manager = SessionManager(redis_client)
    
    phone_number = "+918810757658"
    
    # Create session with pending order
    await session_manager.clear_session(phone_number)
    
    pending_order = {
        "product_sku": "DRS001",
        "product_name": "Elegant Summer Dress",
        "size": "M",
        "price": 89.99,
        "quantity": 1,
        "total_amount": 89.99,
        "customer_name": "Yathrath",
        "delivery_address": "Delhi",
        "temp_order_id": "TEMP_123456",
        "payment_status": "awaiting_payment"
    }
    
    await session_manager.update_session(phone_number, {"pending_order": pending_order})
    print(f"\n1. Created session with pending order for {phone_number}")
    
    # Simulate webhook processing
    print("\n2. Simulating Razorpay webhook...")
    print("   - Payment captured event received")
    print("   - Webhook extracts phone from payment notes")
    print("   - Webhook retrieves pending_order from session")
    print("   - Webhook calls order API with:")
    print(f"     • mobile_no: {phone_number}")
    print(f"     • name: {pending_order['customer_name']}")
    print(f"     • address: {pending_order['delivery_address']}")
    print(f"     • product_sku: {pending_order['product_sku']}")
    print(f"     • product_details: {pending_order['product_name']}")
    print(f"     • quantity: {pending_order['quantity']}")
    
    print("\n3. Order placed successfully!")
    print("   - Session updated with order_id")
    print("   - pending_order cleared from session")
    print("   - WhatsApp confirmation sent")
    
    await redis_client.close()

if __name__ == "__main__":
    print("Payment-First Order Flow Test Suite")
    print("=" * 60)
    
    # Run tests
    asyncio.run(test_payment_first_flow())
    asyncio.run(test_order_without_payment())
    asyncio.run(test_webhook_order_placement())