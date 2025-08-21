"""
Test script to verify the mem0 wrapper fix
"""

import asyncio
import logging
import sys
import os
from dotenv import load_dotenv

# Add the project root to Python path
sys.path.insert(0, '/mnt/c/Users/shiva/Desktop/Coustomer connect/clothing-tryon-bot')

# Load environment variables
load_dotenv()

# Override qdrant path for testing to avoid conflicts
os.environ['TEST_MODE'] = 'true'

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def test_mem0_fix():
    """Test the mem0 wrapper fix"""
    try:
        # Import after setting up the path
        from src.memory.mem0_manager import mem0_manager
        
        logger.info("Testing mem0 fix...")
        
        # Initialize mem0
        init_result = await mem0_manager.initialize()
        logger.info(f"Mem0 initialization result: {init_result}")
        
        if not init_result:
            logger.error("Failed to initialize mem0")
            return
        
        # Test adding a conversation memory
        logger.info("Testing add_conversation_memory...")
        memory_id = await mem0_manager.add_conversation_memory(
            user_id="test_user_918810757656",
            user_message="Hello, I'm looking for a red dress",
            bot_response="I'd be happy to help you find a red dress! What size are you looking for?",
            metadata={"test": True}
        )
        
        logger.info(f"Memory ID: {memory_id}")
        
        # Test getting user context
        logger.info("Testing get_user_context...")
        context = await mem0_manager.get_user_context(
            user_id="test_user_918810757656",
            limit=5
        )
        
        logger.info(f"User context: {context}")
        
        logger.info("Test completed successfully!")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())


if __name__ == "__main__":
    asyncio.run(test_mem0_fix())