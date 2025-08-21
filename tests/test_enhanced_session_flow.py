#!/usr/bin/env python3
"""
Test the enhanced session flow where:
1. Client gets complete session data
2. Passes it to LLM in prompt
3. LLM updates via update_session tool
"""

import asyncio
import json
from src.mcp.clothing_mcp_client import ClothingMCPClient
from src.core.session_manager import SessionManager
import redis.asyncio as redis

async def test_enhanced_flow():
    """Test the enhanced session flow"""
    print("🧪 Testing Enhanced Session Flow\n")
    
    # Initialize components
    print("1️⃣ Initializing components...")
    
    # Initialize Redis
    redis_client = await redis.from_url("redis://localhost:6379/0")
    session_manager = SessionManager(redis_client)
    
    # Initialize MCP client
    client = ClothingMCPClient()
    await client.initialize()
    
    test_phone = "+919876543210"
    
    # Clear any existing session
    await session_manager.clear_session(test_phone)
    
    print("✅ Components initialized\n")
    
    # Test 1: Fashion query
    print("2️⃣ Testing fashion query...")
    
    response = await client.process_query(
        query="Show me some shirts",
        phone_number=test_phone
    )
    
    print(f"Response: {response['text'][:100]}...")
    
    # Check if session was updated
    session = await session_manager.get_session(test_phone)
    print(f"Fashion service state: {session.get('fashion', {}).get('service_state', 'N/A')}")
    print(f"Active services: {session.get('user_data', {}).get('user_active_services', [])}")
    
    # Test 2: Beauty query
    print("\n3️⃣ Testing beauty query...")
    
    response = await client.process_query(
        query="I need help with my skincare routine",
        phone_number=test_phone
    )
    
    print(f"Response: {response['text'][:100]}...")
    
    # Check if beauty service was activated
    session = await session_manager.get_session(test_phone)
    print(f"Beauty service state: {session.get('beauty', {}).get('service_state', 'N/A')}")
    print(f"Active services: {session.get('user_data', {}).get('user_active_services', [])}")
    
    # Test 3: Check conversation history
    print("\n4️⃣ Checking conversation history...")
    
    conv_data = session.get('conversation_data', {})
    print(f"Message count: {conv_data.get('message_count', 0)}")
    print(f"History entries: {len(conv_data.get('history', []))}")
    
    # Test 4: Simulate product selection
    print("\n5️⃣ Simulating product selection...")
    
    # First get some products
    response = await client.process_query(
        query="Show me blue shirts under 2000",
        phone_number=test_phone
    )
    
    # Then select one
    response = await client.process_query(
        query="I like the first one",
        phone_number=test_phone
    )
    
    # Check if product was selected
    session = await session_manager.get_session(test_phone)
    fashion_data = session.get('fashion', {})
    selected_product = fashion_data.get('selected_product_data', {})
    
    if selected_product:
        print(f"✅ Product selected: {selected_product.get('name', 'Unknown')}")
        print(f"   SKU: {selected_product.get('sku', 'N/A')}")
        print(f"   Price: ₹{selected_product.get('price', 0)}")
    else:
        print("❌ No product selected")
    
    # Test 5: Check user profile updates
    print("\n6️⃣ Checking user profile...")
    
    user_data = session.get('user_data', {})
    user_info = user_data.get('user_info', {})
    
    print(f"User name: {user_info.get('name', 'Not set')}")
    print(f"Location: {user_info.get('location', 'Not set')}")
    print(f"Created: {user_info.get('created_at', 'Unknown')}")
    
    # Display session structure
    print("\n📊 Session Structure Summary:")
    print(f"- user_data: {'✅' if 'user_data' in session else '❌'}")
    print(f"- fashion: {'✅' if 'fashion' in session else '❌'}")
    print(f"- beauty: {'✅' if 'beauty' in session else '❌'}")
    print(f"- service_support: {'✅' if 'service_support' in session else '❌'}")
    print(f"- conversation_data: {'✅' if 'conversation_data' in session else '❌'}")
    
    # Clean up
    print("\n🧹 Cleaning up...")
    await client.close()
    await session_manager.clear_session(test_phone)
    await redis_client.close()
    
    print("\n✅ Test completed successfully!")

if __name__ == "__main__":
    asyncio.run(test_enhanced_flow())