#!/usr/bin/env python3
"""
Test script to demonstrate the complete flow:
1. Browse clothes
2. Virtual try-on
3. Place order when user confirms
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

from src.mcp.fixed_mcp_client import FixedMCPClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def test_complete_flow():
    """Test the complete user flow"""
    
    # Test user details
    phone_number = "+1234567890"
    user_name = "Test User"
    user_image_url = "https://example.com/user_photo.jpg"  # Replace with actual user photo
    
    client = FixedMCPClient(phone_number)
    
    try:
        print("🚀 Starting Complete Flow Test")
        print("="*60)
        
        # Connect to server
        print("\n1️⃣ Connecting to MCP server...")
        await client.connect()
        print("✅ Connected successfully")
        
        # Update session with user details
        print("\n2️⃣ Setting up user session...")
        session_result = await client.call_tool(
            "update_session",
            {
                "phone_number": phone_number,
                "updates": {
                    "user_details": {
                        "name": user_name,
                        "phone": phone_number,
                        "email": "test@example.com"
                    },
                    "browsing_state": {
                        "current_category": "tshirt",
                        "viewed_items": []
                    }
                }
            }
        )
        print(f"✅ Session updated: {session_result['message']}")
        
        # Simulate browsing - user selects a product
        selected_sku = "TSH001"  # Classic Cotton T-Shirt
        selected_product = {
            "sku": selected_sku,
            "name": "Classic Cotton T-Shirt",
            "price": 29.99,
            "category": "tshirt"
        }
        
        print(f"\n3️⃣ User selected: {selected_product['name']} (SKU: {selected_sku})")
        
        # Get the actual image path
        image_base_path = os.path.join(project_root, "cloths_image")
        product_image_path = os.path.join(image_base_path, "14556_00.jpg")
        
        # Convert to file URL
        if os.name == 'nt':  # Windows
            product_image_url = f"file:///{product_image_path.replace(chr(92), '/')}"
        else:
            product_image_url = f"file://{product_image_path}"
        
        print(f"   Product image: {product_image_url}")
        
        # Virtual try-on
        print("\n4️⃣ Processing virtual try-on...")
        tryon_result = await client.call_tool(
            "virtual_tryon",
            {
                "user_phone": phone_number,
                "user_image_url": user_image_url,
                "product_image_url": product_image_url,
                "category": selected_product["category"],
                "product_sku": selected_sku
            }
        )
        
        if tryon_result.get('success'):
            print(f"✅ Try-on successful!")
            print(f"   Generated image: {tryon_result['generated_image_url']}")
            
            # Update session with try-on result
            await client.call_tool(
                "update_session",
                {
                    "phone_number": phone_number,
                    "updates": {
                        "last_tryon": {
                            "product_sku": selected_sku,
                            "result_url": tryon_result['generated_image_url'],
                            "timestamp": datetime.now().isoformat()
                        },
                        "selected_product": selected_product
                    }
                }
            )
            
            # Simulate user confirmation
            print("\n5️⃣ User confirms: 'OK, I want to buy this!'")
            
            # Prepare order
            print("\n6️⃣ Creating order...")
            order_result = await client.call_tool(
                "place_order",
                {
                    "phone_number": phone_number,
                    "items": [
                        {
                            "sku": selected_sku,
                            "name": selected_product["name"],
                            "quantity": 1,
                            "size": "L",
                            "color": "Black",
                            "price": selected_product["price"]
                        }
                    ],
                    "delivery_address": "123 Test Street, Test City, TC 12345",
                    "contact_info": {
                        "name": user_name,
                        "phone": phone_number,
                        "email": "test@example.com"
                    },
                    "notes": "Please deliver between 2-5 PM"
                }
            )
            
            if order_result.get('success'):
                print(f"✅ Order placed successfully!")
                print(f"   Order ID: {order_result['order_id']}")
                print(f"   Total: ${order_result['total_amount']}")
                print(f"   Status: {order_result['status']}")
                
                # Update session with order info
                await client.call_tool(
                    "update_session",
                    {
                        "phone_number": phone_number,
                        "updates": {
                            "last_order": {
                                "order_id": order_result['order_id'],
                                "total_amount": order_result['total_amount'],
                                "created_at": datetime.now().isoformat()
                            },
                            "order_state": "completed"
                        }
                    }
                )
                
                print("\n🎉 Complete flow test successful!")
                print("\n📝 Summary:")
                print(f"   - User: {user_name} ({phone_number})")
                print(f"   - Product: {selected_product['name']}")
                print(f"   - Try-on: Completed")
                print(f"   - Order: {order_result['order_id']}")
                
            else:
                print(f"❌ Order failed: {order_result.get('message', 'Unknown error')}")
                
        else:
            print(f"❌ Try-on failed: {tryon_result.get('message', 'Unknown error')}")
        
    except Exception as e:
        print(f"\n❌ Error during flow: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        print("\n7️⃣ Cleaning up...")
        await client.cleanup()
        print("✅ Cleanup complete")


async def test_with_actual_image():
    """Test with an actual uploaded image"""
    print("\n" + "="*60)
    print("INTERACTIVE TEST MODE")
    print("="*60)
    
    phone_number = input("Enter phone number (or press Enter for default +1234567890): ").strip()
    if not phone_number:
        phone_number = "+1234567890"
    
    user_image_url = input("Enter user image URL (or press Enter for mock): ").strip()
    if not user_image_url:
        user_image_url = "https://via.placeholder.com/512x512.png?text=User+Photo"
    
    print(f"\nUsing:")
    print(f"  Phone: {phone_number}")
    print(f"  Image: {user_image_url}")
    
    # Run the flow with provided details
    await test_complete_flow()


if __name__ == "__main__":
    print("🛍️  Complete Try-On to Order Flow Test")
    print("="*60)
    
    # First, make sure the clothes collection is populated
    print("\n⚠️  Note: Make sure you've run 'populate_clothes_collection.py' first!")
    
    choice = input("\nSelect test mode:\n1. Run with default test data\n2. Run with custom input\nChoice (1/2): ").strip()
    
    if choice == "2":
        asyncio.run(test_with_actual_image())
    else:
        asyncio.run(test_complete_flow())