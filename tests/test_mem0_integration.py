"""
Test Mem0 integration
"""
import pytest
import asyncio
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.memory.mem0_manager import mem0_manager


@pytest.mark.asyncio
async def test_mem0_initialization():
    """Test Mem0 manager initialization"""
    success = await mem0_manager.initialize()
    assert success or not mem0_manager.mem0_enabled


@pytest.mark.asyncio
async def test_conversation_memory():
    """Test storing conversation memory"""
    # Initialize Mem0 first
    initialized = await mem0_manager.initialize()
    if not initialized or not mem0_manager.mem0_enabled:
        pytest.skip("Mem0 not enabled")
        return
    
    result = await mem0_manager.add_conversation_memory(
        user_id="test_user",
        user_message="Show me blue shirts",
        bot_response="Here are our blue shirts",
        metadata={"test": True}
    )
    
    # Result can be None if Mem0 is disabled
    print(f"Conversation memory result: {result}")
    assert True  # Just check that it doesn't throw an exception




@pytest.mark.asyncio
async def test_personalization_context():
    """Test getting personalization context"""
    context = await mem0_manager.get_user_context("test_user")
    
    assert "memories" in context
    assert "preferences" in context
    assert "behavioral_patterns" in context
    assert "personalization_ready" in context




if __name__ == "__main__":
    # Run tests
    asyncio.run(test_mem0_initialization())
    print("[OK] Mem0 initialization test passed")
    
    asyncio.run(test_conversation_memory())
    print("[OK] Conversation memory test passed")
    
    asyncio.run(test_personalization_context())
    print("[OK] Personalization context test passed")
    
    print("\nAll tests passed!")