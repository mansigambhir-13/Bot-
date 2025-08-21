"""
Test script for Mem0 to MongoDB sync functionality
"""
import asyncio
import os
import sys
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models.database import init_db, User
from src.models.customer_profile import CustomerProfile
from src.services.mem0_mongodb_sync import get_sync_service
from src.memory.mem0_manager import mem0_manager
from src.core.llm_memory_parser import LLMMemoryParser
from beanie import init_beanie
import motor.motor_asyncio


async def test_llm_parser():
    """Test LLM memory parser"""
    print("\n=== Testing LLM Memory Parser ===")
    
    parser = LLMMemoryParser()
    
    # Sample memories
    test_memories = [
        {
            "memory": "My name is Priya Sharma and I prefer cotton sarees",
            "created_at": "2024-01-10"
        },
        {
            "memory": "I usually shop for formal wear and my budget is around 2000-5000 rupees",
            "created_at": "2024-01-11"
        },
        {
            "memory": "I love brands like FabIndia and Biba. My email is priya.sharma@email.com",
            "created_at": "2024-01-12"
        },
        {
            "memory": "I'm looking for blue and green colored outfits for office wear",
            "created_at": "2024-01-13"
        }
    ]
    
    # Parse memories
    extracted_data = await parser.parse_memories(test_memories, "+919876543210")
    
    print(f"Extracted personal info: {extracted_data.get('personal_info')}")
    print(f"Style preferences: {extracted_data.get('style_preferences')}")
    print(f"Buying patterns: {extracted_data.get('buying_patterns')}")
    print(f"Segments: {extracted_data.get('segments')}")
    
    return extracted_data


async def test_sync_flow():
    """Test complete sync flow"""
    print("\n=== Testing Complete Sync Flow ===")
    
    # Initialize database
    await init_db()
    
    sync_service = get_sync_service()
    test_phone = "+919876543210"
    
    # 1. Create test user
    print("\n1. Creating test user...")
    user = await User.find_one(User.phone_number == test_phone)
    if not user:
        user = User(
            phone_number=test_phone,
            name="Test User",
            created_at=datetime.utcnow()
        )
        await user.save()
        print(f"Created user: {user.phone_number}")
    else:
        print(f"User already exists: {user.phone_number}")
    
    # 2. Add some test memories to Mem0
    print("\n2. Adding test memories to Mem0...")
    test_conversations = [
        ("Hi, I'm looking for casual wear", "Hello! I'd be happy to help you find casual wear. What style are you looking for?"),
        ("My name is Priya and I prefer cotton clothes", "Nice to meet you, Priya! Cotton is a great choice for comfort."),
        ("I usually spend around 3000 rupees per outfit", "I'll show you options within your budget of 3000 rupees."),
        ("I love bright colors like red and yellow", "Great! I'll focus on bright colored options for you."),
        ("Can you show me some kurtis from W or Biba?", "Here are some beautiful kurtis from W and Biba.")
    ]
    
    for user_msg, bot_msg in test_conversations:
        memory_id = await mem0_manager.add_conversation_memory(
            user_id=test_phone,
            user_message=user_msg,
            bot_response=bot_msg,
            metadata={"test": True}
        )
        print(f"Added memory: {memory_id}")
    
    # 3. Run sync
    print("\n3. Running sync...")
    sync_result = await sync_service.sync_user_memories(test_phone, force=True)
    print(f"Sync result: {sync_result}")
    
    # 4. Verify data in MongoDB
    print("\n4. Verifying synced data...")
    
    # Check User updates
    updated_user = await User.find_one(User.phone_number == test_phone)
    print(f"\nUser data:")
    print(f"  Name: {updated_user.name}")
    print(f"  Email: {updated_user.email}")
    print(f"  Has Profile: {updated_user.has_profile}")
    print(f"  Total Orders: {updated_user.total_orders}")
    
    # Check CustomerProfile
    profile = await CustomerProfile.find_one(CustomerProfile.phone_number == test_phone)
    if profile:
        print(f"\nCustomer Profile:")
        print(f"  Personal Info: {profile.personal_info}")
        print(f"  Style Preferences: {profile.style_preferences}")
        print(f"  Buying Patterns: {profile.buying_patterns}")
        print(f"  Segments: {profile.segments}")
        print(f"  AI Insights: {profile.ai_insights}")
        print(f"  Sync Status: {profile.mem0_sync}")
    else:
        print("No customer profile found!")
    
    # 5. Test real-time update
    print("\n5. Testing real-time update...")
    update_result = await sync_service.real_time_update(
        phone_number=test_phone,
        new_memory="My email is priya.sharma@example.com and I'm from Mumbai",
        memory_type="profile_update"
    )
    print(f"Real-time update result: {update_result}")
    
    # 6. Get customer insights
    print("\n6. Getting customer insights...")
    insights = await sync_service.get_customer_insights(test_phone)
    if insights:
        print(f"Customer Insights:")
        print(f"  Segments: {insights.get('segments')}")
        print(f"  Profile Completeness: {insights.get('profile_completeness')}%")
        print(f"  Preferences: {insights.get('preferences')}")
    
    return sync_result


async def test_batch_sync():
    """Test batch sync functionality"""
    print("\n=== Testing Batch Sync ===")
    
    sync_service = get_sync_service()
    
    # Run batch sync
    results = await sync_service.batch_sync_all_users(limit=10)
    print(f"Batch sync results: {results}")
    
    return results


async def cleanup_test_data():
    """Clean up test data"""
    print("\n=== Cleaning up test data ===")
    
    test_phone = "+919876543210"
    
    # Delete test user
    user = await User.find_one(User.phone_number == test_phone)
    if user:
        await user.delete()
        print("Deleted test user")
    
    # Delete test profile
    profile = await CustomerProfile.find_one(CustomerProfile.phone_number == test_phone)
    if profile:
        await profile.delete()
        print("Deleted test profile")


async def main():
    """Run all tests"""
    try:
        # Test LLM parser
        await test_llm_parser()
        
        # Test complete sync flow
        await test_sync_flow()
        
        # Test batch sync
        # await test_batch_sync()
        
        # Optionally cleanup
        # await cleanup_test_data()
        
        print("\n=== All tests completed! ===")
        
    except Exception as e:
        print(f"\nError during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())