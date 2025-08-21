#!/usr/bin/env python3
"""
Test script to debug Mem0 implementation with enhanced logging
"""

import asyncio
import logging
import os
import sys
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f'mem0_debug_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    ]
)

from src.memory.mem0_manager import mem0_manager
from src.core.session_manager import SessionManager
from src.services.personalization_service import PersonalizationService

async def test_mem0_operations():
    """Test basic Mem0 operations"""
    print("\n=== Testing Mem0 Operations ===\n")
    
    # Test 1: Initialize Mem0
    print("1. Testing Mem0 initialization...")
    initialized = await mem0_manager.initialize()
    print(f"   Initialization result: {initialized}")
    
    if not initialized:
        print("   [ERROR] Mem0 failed to initialize")
        return
    
    # Test 2: Add conversation memory
    print("\n2. Testing conversation memory storage...")
    test_user = "+1234567890"
    memory_id = await mem0_manager.add_conversation_memory(
        user_id=test_user,
        user_message="I'm looking for blue shirts in size L",
        bot_response="Here are some blue shirts in size L for you",
        metadata={"test": True}
    )
    print(f"   Memory ID: {memory_id}")
    
    # Test 3: Get user context
    print("\n3. Testing user context retrieval...")
    try:
        context = await mem0_manager.get_user_context(test_user)
        print(f"   Context keys: {list(context.keys())}")
        print(f"   Memories count: {len(context.get('memories', []))}")
        print(f"   Personalization ready: {context.get('personalization_ready')}")
    except Exception as e:
        print(f"   [ERROR] Failed to get user context: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 4: Add user preference
    print("\n4. Testing user preference storage...")
    pref_id = await mem0_manager.add_user_preference(
        user_id=test_user,
        preference_type="product_preferences",
        preference_data={
            "colors": ["blue", "black"],
            "sizes": ["L", "XL"],
            "price_range": {"min": 500, "max": 2000}
        }
    )
    print(f"   Preference ID: {pref_id}")
    
    # Test 5: Get context again
    print("\n5. Testing context after adding preference...")
    try:
        context = await mem0_manager.get_user_context(test_user)
        print(f"   Preferences: {context.get('preferences', {})}")
    except Exception as e:
        print(f"   [ERROR] Failed to get user context: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n=== Test Complete ===\n")

async def test_session_personalization():
    """Test session with personalization"""
    print("\n=== Testing Session Personalization ===\n")
    
    # Create a mock Redis client
    import redis.asyncio as redis
    redis_client = await redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))
    
    # Create session manager
    session_manager = SessionManager(redis_client)
    
    # Test user
    test_user = "+1234567890"
    
    # Get session with personalization
    print("1. Getting session with personalization...")
    try:
        session = await session_manager.get_session_with_personalization(test_user)
        print(f"   Session keys: {list(session.keys())}")
        print(f"   Personalization loaded: {session.get('personalization_loaded', False)}")
    except Exception as e:
        print(f"   [ERROR] Failed to get session with personalization: {e}")
        import traceback
        traceback.print_exc()
    
    # Close Redis
    await redis_client.close()
    
    print("\n=== Test Complete ===\n")

async def main():
    """Run all tests"""
    await test_mem0_operations()
    await test_session_personalization()

if __name__ == "__main__":
    asyncio.run(main())