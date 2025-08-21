"""
Test end-to-end personalization flow
"""
import pytest
import asyncio
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.personalization_service import PersonalizationService
from src.core.session_manager import SessionManager
import redis.asyncio as redis


@pytest.mark.asyncio
async def test_personalization_flow():
    """Test complete personalization flow"""
    # Setup
    redis_client = await redis.from_url("redis://localhost:6379")
    session_manager = SessionManager(redis_client)
    personalization_service = PersonalizationService(session_manager)
    
    phone_number = "+1234567890"
    
    # Simulate conversation
    await personalization_service.process_conversation(
        phone_number=phone_number,
        user_message="I'm looking for blue shirts in size L",
        bot_response="Here are our blue shirts in size L",
        metadata={"test": True}
    )
    
    # Get personalized context
    context = await personalization_service.get_personalized_context(phone_number)
    
    assert context["user_id"] == phone_number
    assert "preferences" in context
    
    # Test session integration
    session = await session_manager.get_session(phone_number)
    enhanced_session = await personalization_service.load_personalization_to_session(
        phone_number, session
    )
    
    assert "personalization_loaded" in enhanced_session
    
    # Cleanup
    await redis_client.close()


if __name__ == "__main__":
    asyncio.run(test_personalization_flow())
    print("Personalization flow test passed!")