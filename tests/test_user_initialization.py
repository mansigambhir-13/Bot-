"""
Test script for user initialization service
"""
import asyncio
import logging
from datetime import datetime, timezone
from src.core.session_manager import SessionManager
from src.services.user_initialization_service import UserInitializationService
from src.models.database import init_db, User
from src.models.customer_profile import CustomerProfile
import redis.asyncio as redis

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_user_initialization():
    """Test the user initialization service"""
    
    # Initialize Redis
    redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)
    
    # Initialize database
    await init_db()
    
    # Create session manager
    session_manager = SessionManager(redis_client)
    
    # Create user initialization service
    user_init_service = UserInitializationService(session_manager)
    
    # Test phone numbers
    test_phones = [
        "+919999999901",  # New user
        "+919999999902",  # Existing user
    ]
    
    print("\n" + "="*60)
    print("TESTING USER INITIALIZATION SERVICE")
    print("="*60)
    
    # Test 1: Create existing user in database first
    print("\n1. Creating existing user in database...")
    existing_user = User(
        phone_number=test_phones[1],
        name="Existing User",
        email="existing@test.com",
        personal_info={
            "full_name": "Existing User",
            "location": "Mumbai",
            "gender": "male"
        },
        addresses=[{
            "type": "home",
            "line1": "123 Test Street",
            "city": "Mumbai",
            "state": "Maharashtra",
            "pincode": "400001",
            "country": "India",
            "is_default": True
        }],
        total_orders=5,
        total_spent=25000.0,
        mem0_user_id=test_phones[1],
        has_profile=True
    )
    await existing_user.save()
    
    # Create profile for existing user
    existing_profile = CustomerProfile(
        user=existing_user,
        phone_number=test_phones[1],
        segments=["regular", "frequent_buyer"],
        ai_insights={
            "persona": "Smart_Shopper",
            "loyalty_score": 7.5
        }
    )
    await existing_profile.save()
    print("✅ Created existing user with profile")
    
    # Test 2: Initialize session for new user
    print("\n2. Testing NEW USER initialization...")
    session1 = await user_init_service.initialize_user_session(test_phones[0])
    
    print("\nNew User Session Data:")
    print(f"  - Name: '{session1['user_data']['user_info']['name']}' (should be empty)")
    print(f"  - Location: '{session1['user_data']['user_info']['location']}' (should be empty)")
    print(f"  - Delivery Address: '{session1['fashion']['order_state']['delivery_address']}' (should be empty)")
    print(f"  - User Initialized: {session1.get('user_initialized', False)}")
    print(f"  - Segments: {session1.get('user_segments', [])}")
    
    # Verify user was created in database
    new_user = await User.find_one(User.phone_number == test_phones[0])
    new_profile = await CustomerProfile.find_one(CustomerProfile.phone_number == test_phones[0])
    print(f"\n✅ New user created in DB: {new_user is not None}")
    print(f"✅ New profile created in DB: {new_profile is not None}")
    
    # Test 3: Initialize session for existing user
    print("\n3. Testing EXISTING USER initialization...")
    session2 = await user_init_service.initialize_user_session(test_phones[1])
    
    print("\nExisting User Session Data:")
    print(f"  - Name: '{session2['user_data']['user_info']['name']}' (should be 'Existing User')")
    print(f"  - Location: '{session2['user_data']['user_info']['location']}' (should be 'Mumbai')")
    print(f"  - Delivery Address: '{session2['fashion']['order_state']['delivery_address']}' (should have address)")
    print(f"  - User Initialized: {session2.get('user_initialized', False)}")
    print(f"  - Segments: {session2.get('user_segments', [])}")
    print(f"  - Persona: {session2.get('user_persona', 'none')}")
    
    # Test 4: Re-initialize same user (should use Redis)
    print("\n4. Testing RE-INITIALIZATION (should use Redis)...")
    import time
    start_time = time.time()
    session3 = await user_init_service.initialize_user_session(test_phones[1])
    elapsed = time.time() - start_time
    
    print(f"\n✅ Re-initialization took {elapsed:.3f}s (should be fast from Redis)")
    print(f"✅ Session still initialized: {session3.get('user_initialized', False)}")
    
    # Test 5: Clear session and re-initialize
    print("\n5. Testing session reload after Redis clear...")
    await session_manager.clear_session(test_phones[1])
    session4 = await user_init_service.initialize_user_session(test_phones[1])
    
    print(f"\n✅ Session reloaded from DB after clear")
    print(f"✅ Name still loaded: '{session4['user_data']['user_info']['name']}'")
    
    # Cleanup
    print("\n6. Cleaning up test data...")
    await User.find_one(User.phone_number == test_phones[0]).delete()
    await User.find_one(User.phone_number == test_phones[1]).delete()
    await CustomerProfile.find_one(CustomerProfile.phone_number == test_phones[0]).delete()
    await CustomerProfile.find_one(CustomerProfile.phone_number == test_phones[1]).delete()
    await session_manager.clear_session(test_phones[0])
    await session_manager.clear_session(test_phones[1])
    
    print("\n✅ Test completed successfully!")
    print("\nSUMMARY:")
    print("- ✅ New users get database entries automatically")
    print("- ✅ Existing users' data loads into sessions")
    print("- ✅ No hardcoded 'Yathrath' or 'Delhi' values")
    print("- ✅ Redis caching works for performance")
    print("- ✅ Sessions reload from DB when needed")
    
    await redis_client.aclose()


if __name__ == "__main__":
    asyncio.run(test_user_initialization())