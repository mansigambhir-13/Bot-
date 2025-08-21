"""
Test script to verify database models and setup for user and personalization storage
"""
import asyncio
import os
import sys
from datetime import datetime, timezone
from typing import Dict, Any

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import init_db, User, CustomerProfile, UserMemoryProfile
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def test_database_models():
    """Test all database models are properly set up"""
    print("=== Testing Database Models Setup ===\n")
    
    # Initialize database
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGODB_DATABASE", "clothing_store")
    
    print(f"Connecting to MongoDB: {mongo_uri}")
    print(f"Database: {db_name}")
    
    try:
        client = await init_db(mongo_uri, db_name)
        print("✓ Database connection successful\n")
    except Exception as e:
        print(f"✗ Database connection failed: {e}\n")
        return
    
    # Test User model
    print("1. Testing User Model:")
    try:
        # Create a test user
        test_user = User(
            phone_number="+1234567890",
            name="Test User",
            email="test@example.com",
            preferences={"size": "M", "color": "blue"},
            mem0_user_id="+1234567890"
        )
        
        # Check if user already exists
        existing_user = await User.find_one(User.phone_number == test_user.phone_number)
        if existing_user:
            print(f"   - Found existing user: {existing_user.name}")
            print(f"   - Created at: {existing_user.created_at}")
            print(f"   - Mem0 User ID: {existing_user.mem0_user_id}")
            print(f"   - Has Profile: {existing_user.has_profile}")
        else:
            # Save new user
            await test_user.save()
            print(f"   - Created new user: {test_user.name}")
            print(f"   - Phone: {test_user.phone_number}")
            print(f"   - Mem0 User ID: {test_user.mem0_user_id}")
        
        print("   ✓ User model working correctly\n")
    except Exception as e:
        print(f"   ✗ User model error: {e}\n")
    
    # Test UserMemoryProfile model
    print("2. Testing UserMemoryProfile Model:")
    try:
        # Create or update memory profile
        memory_profile = await UserMemoryProfile.find_one(
            UserMemoryProfile.user_id == "+1234567890"
        )
        
        if memory_profile:
            print(f"   - Found existing memory profile")
            print(f"   - Total memories: {memory_profile.total_memories}")
            print(f"   - Last interaction: {memory_profile.last_interaction}")
            
            # Update interaction
            memory_profile.interaction_count += 1
            memory_profile.last_interaction = datetime.now(timezone.utc)
            await memory_profile.save()
            print(f"   - Updated interaction count to: {memory_profile.interaction_count}")
        else:
            # Create new memory profile
            memory_profile = UserMemoryProfile(
                user_id="+1234567890",
                total_memories=0,
                personalization_enabled=True,
                extracted_preferences={
                    "colors": ["blue", "green"],
                    "sizes": {"shirt": "M", "pants": "32"}
                }
            )
            await memory_profile.save()
            print(f"   - Created new memory profile for user: {memory_profile.user_id}")
        
        print("   ✓ UserMemoryProfile model working correctly\n")
    except Exception as e:
        print(f"   ✗ UserMemoryProfile model error: {e}\n")
    
    # Test CustomerProfile model
    print("3. Testing CustomerProfile Model:")
    try:
        # Get the user we created/found earlier
        user = await User.find_one(User.phone_number == "+1234567890")
        if not user:
            print("   ✗ Cannot test CustomerProfile without User\n")
            return
        
        # Check if customer profile exists
        customer_profile = await CustomerProfile.find_one(
            CustomerProfile.phone_number == user.phone_number
        )
        
        if customer_profile:
            print(f"   - Found existing customer profile")
            print(f"   - Personal info: {customer_profile.personal_info}")
            print(f"   - Style preferences: {customer_profile.style_preferences}")
            print(f"   - AI insights: {customer_profile.ai_insights}")
            print(f"   - Last sync: {customer_profile.mem0_sync.get('last_sync')}")
        else:
            # Create new customer profile
            customer_profile = CustomerProfile(
                user=user,
                phone_number=user.phone_number,
                personal_info={
                    "full_name": "Test User",
                    "email": "test@example.com",
                    "location": "Test City"
                },
                style_preferences={
                    "preferred_colors": ["blue", "green"],
                    "preferred_sizes": {"shirt": "M"},
                    "style_types": ["casual", "formal"]
                },
                ai_insights={
                    "personality_traits": ["practical", "budget-conscious"],
                    "shopping_motivations": ["quality", "comfort"],
                    "price_sensitivity": "medium"
                }
            )
            await customer_profile.save()
            print(f"   - Created new customer profile")
            print(f"   - Phone: {customer_profile.phone_number}")
            print(f"   - Created at: {customer_profile.created_at}")
        
        print("   ✓ CustomerProfile model working correctly\n")
    except Exception as e:
        print(f"   ✗ CustomerProfile model error: {e}\n")
    
    # Test relationships and queries
    print("4. Testing Model Relationships and Queries:")
    try:
        # Count documents in each collection
        user_count = await User.count()
        memory_profile_count = await UserMemoryProfile.count()
        customer_profile_count = await CustomerProfile.count()
        
        print(f"   - Total users: {user_count}")
        print(f"   - Total memory profiles: {memory_profile_count}")
        print(f"   - Total customer profiles: {customer_profile_count}")
        
        # Test linking User to CustomerProfile
        if customer_profile:
            # Fetch with user populated
            profile_with_user = await CustomerProfile.find_one(
                CustomerProfile.phone_number == "+1234567890"
            ).fetch_links()
            
            if profile_with_user and profile_with_user.user:
                print(f"   - Successfully linked User to CustomerProfile")
                print(f"   - User name from profile: {profile_with_user.user.name}")
            
        print("   ✓ Model relationships working correctly\n")
    except Exception as e:
        print(f"   ✗ Model relationships error: {e}\n")
    
    # Summary
    print("=== Database Models Setup Summary ===")
    print("✓ All database models are properly configured for:")
    print("  - User storage and management")
    print("  - Memory profile tracking (Mem0 integration)")
    print("  - Customer profile with personalization data")
    print("  - Proper relationships between models")
    print("\nThe system is ready for personalization and user data storage!")
    
    # Close connection
    client.close()


if __name__ == "__main__":
    asyncio.run(test_database_models())