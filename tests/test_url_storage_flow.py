#!/usr/bin/env python3
"""
Test script to verify that product URLs are properly stored in session
and passed to the virtual try-on service.
"""

import os
import sys
import asyncio
import json

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.mcp.clothing_mcp_client import ClothingMCPClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def test_url_storage_flow():
    """Test that URLs are properly stored and retrieved from session"""
    
    print("🔍 Testing URL Storage and Retrieval Flow")
    print("="*60)
    
    client = ClothingMCPClient()
    
    try:
        # Initialize client
        print("\n1️⃣ Initializing MCP client...")
        await client.initialize()
        print("✅ Client initialized")
        
        # Test phone number
        phone_number = "+1234567890"
        
        # Simulate the flow as the bot would do it
        print("\n2️⃣ Simulating user browsing clothes...")
        
        # Step 1: Get clothes (simulating what happens when user asks for clothes)
        browse_query = "Show me some shirts"
        print(f"User: {browse_query}")
        
        response = await client.process_query(
            query=browse_query,
            phone_number=phone_number,
            uploaded_images=None
        )
        
        print(f"Bot response: {response.get('text', '')[:200]}...")
        
        # Step 2: Simulate user selecting an item
        # The bot should call update_session to store the selected item with its URL
        select_query = "I like the first one"
        print(f"\n3️⃣ User: {select_query}")
        
        response = await client.process_query(
            query=select_query,
            phone_number=phone_number,
            uploaded_images=None
        )
        
        print(f"Bot response: {response.get('text', '')[:200]}...")
        
        # Step 3: Check session to verify URL was stored
        print("\n4️⃣ Checking session data...")
        if client.session_manager:
            session = await client.session_manager.get_session(phone_number)
            selected_item = session.get('browsing_state', {}).get('selected_item')
            
            if selected_item:
                print("✅ Selected item stored in session:")
                print(f"   - SKU: {selected_item.get('sku')}")
                print(f"   - Name: {selected_item.get('name')}")
                print(f"   - Category: {selected_item.get('category')}")
                print(f"   - Price: ${selected_item.get('price')}")
                print(f"   - Image URL: {selected_item.get('main_image_url')}")
                
                if not selected_item.get('main_image_url'):
                    print("❌ WARNING: main_image_url is missing!")
                elif not selected_item.get('main_image_url').startswith('http'):
                    print("❌ WARNING: main_image_url is not a valid HTTP URL!")
                else:
                    print("✅ main_image_url is properly stored!")
            else:
                print("❌ No selected item found in session!")
        
        # Step 4: Simulate user uploading image
        print("\n5️⃣ Simulating user photo upload...")
        test_user_image = "https://objectstore.e2enetworks.net/cloths-data/user_images/test_user.jpg"
        
        response = await client.process_query(
            query="",  # User just uploads image, no text
            phone_number=phone_number,
            uploaded_images=[test_user_image]
        )
        
        print(f"Bot response: {response.get('text', '')[:200]}...")
        
        # Check if media URL was returned (indicating try-on was successful)
        if response.get('media_url'):
            print(f"\n✅ Virtual try-on completed successfully!")
            print(f"   Generated image URL: {response['media_url']}")
        else:
            print("\n❌ No media URL returned - virtual try-on may have failed")
        
        # Step 5: Check session again to see try-on state
        if client.session_manager:
            session = await client.session_manager.get_session(phone_number)
            tryon_state = session.get('tryon_state', {})
            
            print("\n6️⃣ Final session state:")
            print(f"   - User image uploaded: {tryon_state.get('user_image_uploaded')}")
            print(f"   - User image URL: {tryon_state.get('user_image_url')}")
            print(f"   - Conversation flow: {session.get('conversation_flow_state')}")
        
    except Exception as e:
        print(f"\n❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        print("\n7️⃣ Cleaning up...")
        await client.cleanup()
        print("✅ Test complete")


async def test_direct_tool_calls():
    """Test direct tool calls to verify URL handling"""
    
    print("\n\n🔧 Testing Direct Tool Calls")
    print("="*60)
    
    client = ClothingMCPClient()
    
    try:
        await client.initialize()
        
        phone_number = "+9876543210"
        
        # Direct tool call: Get clothes
        print("\n1️⃣ Calling get_cloth_product tool directly...")
        result = await client._execute_tool(
            "get_cloth_product",
            {"category": "shirt", "max_price": 100},
            phone_number
        )
        
        if isinstance(result, dict) and 'clothes' in result:
            clothes = result['clothes']
            if clothes and len(clothes) > 0:
                first_item = clothes[0]
                print(f"✅ Found {len(clothes)} items")
                print(f"   First item: {first_item.get('name')}")
                print(f"   Image URL: {first_item.get('main_image_url')}")
                
                # Direct tool call: Update session
                print("\n2️⃣ Calling update_session tool directly...")
                session_result = await client._execute_tool(
                    "update_session",
                    {
                        "phone_number": phone_number,
                        "updates": {
                            "browsing_state": {
                                "selected_item": {
                                    "sku": first_item.get('sku'),
                                    "name": first_item.get('name'),
                                    "price": first_item.get('price'),
                                    "category": first_item.get('category'),
                                    "main_image_url": first_item.get('main_image_url')
                                }
                            }
                        }
                    },
                    phone_number
                )
                
                print(f"✅ Session update result: {session_result.get('message')}")
                
                # Verify session
                if client.session_manager:
                    session = await client.session_manager.get_session(phone_number)
                    stored_url = session.get('browsing_state', {}).get('selected_item', {}).get('main_image_url')
                    print(f"\n3️⃣ Verification:")
                    print(f"   Original URL: {first_item.get('main_image_url')}")
                    print(f"   Stored URL: {stored_url}")
                    print(f"   Match: {'✅ YES' if stored_url == first_item.get('main_image_url') else '❌ NO'}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        await client.cleanup()


if __name__ == "__main__":
    print("🛍️  Product URL Storage Test")
    print("="*60)
    print("This test verifies that product URLs are properly stored in session")
    print("and correctly passed to the virtual try-on service.")
    
    # Run both tests
    asyncio.run(test_url_storage_flow())
    asyncio.run(test_direct_tool_calls())