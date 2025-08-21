"""
Quick test script to verify MongoDB data loading into sessions
"""
import asyncio
import os
import sys
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Add project to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
import redis.asyncio as redis

from src.models.database import User
from src.models.customer_profile import CustomerProfile
from src.core.session_manager import SessionManager


async def test_session_loading():
    """Test that sessions load MongoDB data"""
    
    # Test phone number (should exist in MongoDB from setup script)
    test_phone = "+919876543210"
    
    print(f"Testing session creation for {test_phone}")
    print("-" * 50)
    
    # Initialize MongoDB
    client = AsyncIOMotorClient(os.getenv("MONGODB_URI"))
    database = client[os.getenv("DB_NAME", "Onestep")]
    await init_beanie(
        database=database,
        document_models=[User, CustomerProfile]
    )
    
    # Check if user exists
    user = await User.find_one(User.phone_number == test_phone)
    if user:
        print(f"✓ Found user in MongoDB: {user.name}")
    else:
        print("✗ No user found in MongoDB")
        print("Run 'python scripts/setup_mongodb_collections.py --sample' first")
        return
    
    # Initialize Redis
    redis_client = await redis.from_url(
        f"redis://{os.getenv('REDIS_HOST', 'localhost')}:{os.getenv('REDIS_PORT', 6379)}"
    )
    
    # Clear any existing session
    await redis_client.delete(f"session:{test_phone}")
    print("✓ Cleared existing session")
    
    # Create session manager
    session_manager = SessionManager(redis_client)
    
    # Get session (should create new with DB data)
    print("\nCreating new session...")
    session = await session_manager.get_session(test_phone)
    
    # Verify DB data was loaded
    print("\nVerifying session data:")
    print(f"- DB data loaded: {'✓' if session.get('db_data_loaded') else '✗'}")
    print(f"- User name: {session['user_data']['user_info']['name']}")
    print(f"- User email: {session['user_data']['user_info']['email']}")
    print(f"- User location: {session['user_data']['user_info']['location']}")
    print(f"- User segments: {session['user_data'].get('user_segments', [])}")
    
    # Check legacy fields
    print(f"\nLegacy fields:")
    print(f"- user_details.name: {session['user_details']['name']}")
    print(f"- user_details.address: {session['user_details']['address']}")
    
    # Get session again (should retrieve from Redis)
    print("\nRetrieving existing session...")
    session2 = await session_manager.get_session(test_phone)
    print(f"- Session retrieved from Redis: {'✓' if session2.get('db_data_loaded') else '✗'}")
    
    # Cleanup
    await redis_client.close()
    client.close()
    
    print("\n✓ Test completed successfully!")


if __name__ == "__main__":
    asyncio.run(test_session_loading())