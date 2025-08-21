#!/usr/bin/env python3
"""
Test session migration from old format to new comprehensive schema
"""

import asyncio
import json
from src.core.session_manager import SessionManager
import redis.asyncio as redis
from datetime import datetime

async def test_session_migration():
    """Test migration of old session format to new schema"""
    
    # Initialize Redis client
    redis_client = await redis.from_url("redis://localhost:6379/0")
    session_manager = SessionManager(redis_client)
    
    test_phone = "+918888888888"
    
    print("🔄 Testing Session Migration\n")
    
    # Create an old format session directly in Redis
    print("1️⃣ Creating old format session...")
    old_session = {
        "phone_number": test_phone,
        "conversation_flow_state": "item_selected",
        "user_details": {
            "name": "Test User",
            "id": None,
            "address": "Mumbai"
        },
        "browsing_state": {
            "current_category": "shirt",
            "viewed_items": ["SHT001", "SHT002"],
            "selected_item": {
                "sku": "SHT002",
                "name": "Blue Shirt",
                "price": 49.99,
                "category": "shirt",
                "main_image_url": "https://example.com/shirt.jpg"
            },
            "last_shown_items": []
        },
        "tryon_state": {
            "user_image_uploaded": True,
            "user_image_url": "https://example.com/user.jpg",
            "pending_tryon": False,
            "last_tryon_result": None,
            "awaiting_user_image": False
        },
        "order_state": {
            "selected_items": [{
                "sku": "SHT002",
                "name": "Blue Shirt",
                "size": "M",
                "price": 49.99,
                "quantity": 1
            }],
            "ready_to_order": True,
            "delivery_address": "Mumbai"
        },
        "conversation_history": [
            {"role": "user", "content": "Show me shirts", "timestamp": "2024-01-01T10:00:00"},
            {"role": "assistant", "content": "Here are some shirts", "timestamp": "2024-01-01T10:00:01"}
        ],
        "created_at": "2024-01-01T09:00:00",
        "last_updated": "2024-01-01T10:00:00"
    }
    
    # Save old format session directly
    key = f"session:{test_phone}"
    await redis_client.setex(key, 86400, json.dumps(old_session))
    print("✅ Old format session created")
    
    # Test 2: Retrieve session (should trigger migration)
    print("\n2️⃣ Retrieving session (triggering migration)...")
    migrated_session = await session_manager.get_session(test_phone)
    
    # Verify migration happened
    assert "user_data" in migrated_session, "Session not migrated - missing user_data"
    assert "fashion" in migrated_session, "Session not migrated - missing fashion service"
    assert "beauty" in migrated_session, "Session not migrated - missing beauty service"
    assert "conversation_data" in migrated_session, "Session not migrated - missing conversation_data"
    
    print("✅ Session migrated to new schema")
    
    # Test 3: Verify data preservation
    print("\n3️⃣ Verifying data preservation...")
    
    # Check user data migration
    user_info = migrated_session["user_data"]["user_info"]
    assert user_info["name"] == "Test User", "User name not preserved"
    assert user_info["location"] == "Mumbai", "User location not preserved"
    print("✅ User data migrated correctly")
    
    # Check fashion service migration
    fashion_data = migrated_session["fashion"]
    assert fashion_data["browsing_state"]["selected_item"]["sku"] == "SHT002", "Selected item not preserved"
    assert fashion_data["tryon_state"]["user_image_url"] == "https://example.com/user.jpg", "User image not preserved"
    assert len(fashion_data["order_state"]["selected_items"]) == 1, "Order items not preserved"
    assert fashion_data["cart_items"][0]["sku"] == "SHT002", "Cart items not migrated"
    print("✅ Fashion data migrated correctly")
    
    # Check service state mapping
    assert fashion_data["service_state"] == "product_selected", "Service state not mapped correctly"
    print(f"✅ Service state mapped: {old_session['conversation_flow_state']} → {fashion_data['service_state']}")
    
    # Check conversation data migration
    conv_data = migrated_session["conversation_data"]
    assert len(conv_data["history"]) == 2, "Conversation history not migrated"
    assert conv_data["message_count"] == 2, "Message count not set"
    print("✅ Conversation data migrated correctly")
    
    # Check legacy fields preservation
    assert migrated_session["conversation_flow_state"] == "item_selected", "Legacy flow state not preserved"
    assert len(migrated_session["conversation_history"]) == 2, "Legacy conversation history not preserved"
    print("✅ Legacy fields preserved for backward compatibility")
    
    # Check timestamps preservation
    assert migrated_session["created_at"] == "2024-01-01T09:00:00", "Created timestamp not preserved"
    assert migrated_session["user_data"]["user_info"]["created_at"] == "2024-01-01T09:00:00", "User created timestamp not set"
    print("✅ Timestamps preserved correctly")
    
    # Test 4: Verify new functionality works on migrated session
    print("\n4️⃣ Testing new functionality on migrated session...")
    
    # Add beauty service
    await session_manager.add_active_service(test_phone, "beauty")
    
    # Store face analysis
    face_data = {
        "image_url": "https://example.com/face.jpg",
        "results": {
            "face_shape": "round",
            "skin_tone": "cool",
            "skin_type": "oily"
        }
    }
    await session_manager.store_face_analysis(test_phone, face_data)
    
    # Verify updates
    updated_session = await session_manager.get_session(test_phone)
    assert "beauty" in updated_session["user_data"]["user_active_services"], "Beauty service not added"
    assert updated_session["beauty"]["face_analysis"]["analysis_results"]["face_shape"] == "round", "Face analysis not stored"
    
    print("✅ New functionality works on migrated session")
    
    # Test 5: Clean up
    print("\n🧹 Cleaning up test session...")
    await session_manager.clear_session(test_phone)
    
    # Close Redis connection
    await redis_client.close()
    
    print("\n✅ Session migration test completed successfully!")
    print("\n📊 Migration Summary:")
    print("   - Old format sessions automatically migrated on access")
    print("   - All data preserved in new structure")
    print("   - Legacy fields maintained for compatibility")
    print("   - New functionality works on migrated sessions")
    print("   - Service states properly mapped")

if __name__ == "__main__":
    asyncio.run(test_session_migration())