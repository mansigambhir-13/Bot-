#!/usr/bin/env python3
"""
Test script for the new comprehensive session schema
"""

import asyncio
import json
from src.core.session_manager import SessionManager
import redis.asyncio as redis
from datetime import datetime

async def test_session_schema():
    """Test the new session schema implementation"""
    
    # Initialize Redis client
    redis_client = await redis.from_url("redis://localhost:6379/0")
    session_manager = SessionManager(redis_client)
    
    test_phone = "+919999999999"
    
    print("🧪 Testing New Session Schema\n")
    
    # Test 1: Create new session
    print("1️⃣ Creating new session...")
    session = await session_manager.get_session(test_phone)
    
    # Verify new schema structure
    assert "user_data" in session, "Missing user_data in new schema"
    assert "fashion" in session, "Missing fashion service"
    assert "beauty" in session, "Missing beauty service"
    assert "conversation_data" in session, "Missing conversation_data"
    assert "service_support" in session, "Missing service_support"
    
    print("✅ New session created with comprehensive schema")
    print(f"   - Active services: {session['user_data']['user_active_services']}")
    print(f"   - Fashion state: {session['fashion']['service_state']}")
    print(f"   - Beauty state: {session['beauty']['service_state']}")
    
    # Test 2: Add beauty service
    print("\n2️⃣ Adding beauty service...")
    await session_manager.add_active_service(test_phone, "beauty")
    session = await session_manager.get_session(test_phone)
    
    assert "beauty" in session['user_data']['user_active_services'], "Beauty service not added"
    print("✅ Beauty service added to active services")
    
    # Test 3: Store face analysis
    print("\n3️⃣ Storing face analysis results...")
    face_data = {
        "image_url": "https://example.com/face.jpg",
        "results": {
            "face_shape": "oval",
            "skin_tone": "warm",
            "skin_type": "combination",
            "skin_concerns": ["dark_circles", "uneven_tone"]
        }
    }
    
    await session_manager.store_face_analysis(test_phone, face_data)
    session = await session_manager.get_session(test_phone)
    
    # Verify face analysis stored
    beauty_data = session.get("beauty", {})
    assert beauty_data.get("face_analysis", {}).get("analysis_results"), "Face analysis not stored"
    assert beauty_data.get("service_state") == "face_analyzed", "Beauty state not updated"
    
    # Verify user physical profile updated
    physical_profile = session['user_data']['user_physical_profile']
    assert physical_profile['face_shape'] == "oval", "Face shape not stored in user profile"
    assert physical_profile['skin_type'] == "combination", "Skin type not stored in user profile"
    
    print("✅ Face analysis stored successfully")
    print(f"   - Face shape: {physical_profile['face_shape']}")
    print(f"   - Skin type: {physical_profile['skin_type']}")
    print(f"   - Skin tone: {physical_profile['skin_tone']}")
    
    # Test 4: Store beauty consultation
    print("\n4️⃣ Storing beauty consultation...")
    consultation_data = {
        "consultation_type": "skincare",
        "skin_concerns": ["acne", "dryness"],
        "preferences": {
            "product_types": ["moisturizer", "serum"],
            "budget_range": "medium"
        }
    }
    
    await session_manager.store_beauty_consultation(test_phone, consultation_data)
    session = await session_manager.get_session(test_phone)
    
    beauty_data = session.get("beauty", {})
    assert beauty_data.get("consultation_data"), "Consultation not stored"
    assert beauty_data.get("service_state") == "consultation_active", "Beauty state not updated"
    
    print("✅ Beauty consultation stored")
    print(f"   - Type: {beauty_data['consultation_data']['consultation_type']}")
    print(f"   - Concerns: {beauty_data['consultation_data']['skin_concerns']}")
    
    # Test 5: Update conversation history
    print("\n5️⃣ Testing conversation history...")
    await session_manager.add_to_conversation_history(test_phone, "user", "Show me moisturizers")
    await session_manager.add_to_conversation_history(test_phone, "assistant", "[Showed skincare products]")
    
    session = await session_manager.get_session(test_phone)
    
    # Check new conversation_data structure
    conv_data = session.get("conversation_data", {})
    assert len(conv_data.get("history", [])) == 2, "Conversation history not updated"
    assert conv_data.get("message_count") == 2, "Message count not updated"
    
    # Check legacy conversation_history
    assert len(session.get("conversation_history", [])) == 2, "Legacy conversation history not updated"
    
    print("✅ Conversation history working in both new and legacy formats")
    
    # Test 6: Test backward compatibility with fashion service
    print("\n6️⃣ Testing backward compatibility...")
    
    # Store selected item (legacy method)
    item_data = {
        "sku": "TEST001",
        "name": "Test Product",
        "price": 99.99,
        "category": "test"
    }
    
    await session_manager.store_selected_item(test_phone, item_data)
    session = await session_manager.get_session(test_phone)
    
    # Check both new and legacy locations
    fashion_data = session.get("fashion", {})
    assert fashion_data.get("selected_product_data", {}).get("sku") == "TEST001", "Product not stored in new location"
    assert session.get("browsing_state", {}).get("selected_item", {}).get("sku") == "TEST001", "Product not stored in legacy location"
    
    print("✅ Backward compatibility maintained")
    
    # Test 7: Test service state management
    print("\n7️⃣ Testing service state management...")
    
    # Update fashion service state
    await session_manager.update_service_state(test_phone, "fashion", "order_placement")
    fashion_state = await session_manager.get_service_state(test_phone, "fashion")
    assert fashion_state == "order_placement", "Fashion state not updated"
    
    # Update beauty service state
    await session_manager.update_service_state(test_phone, "beauty", "product_browsing")
    beauty_state = await session_manager.get_service_state(test_phone, "beauty")
    assert beauty_state == "product_browsing", "Beauty state not updated"
    
    print("✅ Service state management working")
    print(f"   - Fashion state: {fashion_state}")
    print(f"   - Beauty state: {beauty_state}")
    
    # Test 8: Test user profile updates
    print("\n8️⃣ Testing user profile updates...")
    
    purchase_data = {
        "preferred_brands": ["Lakme", "Maybelline"],
        "price_range": {"min": 500, "max": 2000},
        "frequent_categories": ["skincare", "makeup"]
    }
    
    await session_manager.update_user_profile(test_phone, "user_purchase_pattern", purchase_data)
    profile = await session_manager.get_user_profile(test_phone, "user_purchase_pattern")
    
    assert profile.get("preferred_brands") == ["Lakme", "Maybelline"], "Purchase pattern not updated"
    print("✅ User profile updates working")
    print(f"   - Preferred brands: {profile['preferred_brands']}")
    print(f"   - Price range: ₹{profile['price_range']['min']}-{profile['price_range']['max']}")
    
    # Clean up test session
    print("\n🧹 Cleaning up test session...")
    await session_manager.clear_session(test_phone)
    
    # Close Redis connection
    await redis_client.close()
    
    print("\n✅ All tests passed! New session schema is working correctly.")
    print("\n📊 Summary:")
    print("   - Comprehensive user-centric schema implemented")
    print("   - Multi-service support (fashion, beauty) working")
    print("   - User profile tracking functional")
    print("   - Backward compatibility maintained")
    print("   - Service-specific state management operational")

if __name__ == "__main__":
    asyncio.run(test_session_schema())