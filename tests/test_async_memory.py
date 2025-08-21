"""
Test script to verify AsyncMemory implementation
"""
import asyncio
import time
import logging
from src.memory.mem0_manager import mem0_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_async_memory():
    """Test the AsyncMemory implementation"""
    
    # Initialize
    logger.info("Initializing Mem0 manager...")
    if not await mem0_manager.initialize():
        logger.error("Failed to initialize Mem0")
        return
    
    # Check if AsyncMemory is available
    if mem0_manager.async_memory:
        logger.info("✅ AsyncMemory is available and initialized!")
    else:
        logger.error("❌ AsyncMemory not available - Mem0 manager cannot function")
    
    # Test adding conversation
    logger.info("\nTesting conversation memory...")
    start_time = time.time()
    
    memory_id = await mem0_manager.add_conversation_memory(
        user_id="test_user",
        user_message="Hi, I'm looking for a blue shirt",
        bot_response="I'd be happy to help you find a blue shirt! Let me show you some options.",
        metadata={"test": True}
    )
    
    add_time = time.time() - start_time
    logger.info(f"✅ Added conversation memory in {add_time:.3f}s - Memory ID: {memory_id}")
    
    # Test searching memories
    logger.info("\nTesting memory search...")
    start_time = time.time()
    
    context = await mem0_manager.get_user_context(
        user_id="test_user",
        query="blue shirt",
        limit=5
    )
    
    search_time = time.time() - start_time
    logger.info(f"✅ Searched memories in {search_time:.3f}s")
    logger.info(f"Found {len(context['memories'])} memories")
    
    # Test getting all memories
    logger.info("\nTesting get all memories...")
    start_time = time.time()
    
    all_context = await mem0_manager.get_user_context(
        user_id="test_user",
        limit=10
    )
    
    get_all_time = time.time() - start_time
    logger.info(f"✅ Got all memories in {get_all_time:.3f}s")
    logger.info(f"Total memories: {len(all_context['memories'])}")
    
    # Summary
    logger.info("\n" + "="*50)
    logger.info("Performance Summary:")
    logger.info(f"  Add Memory: {add_time:.3f}s")
    logger.info(f"  Search Memories: {search_time:.3f}s")
    logger.info(f"  Get All Memories: {get_all_time:.3f}s")
    logger.info(f"  AsyncMemory Available: {'Yes' if mem0_manager.async_memory else 'No'}")
    logger.info("="*50)


if __name__ == "__main__":
    asyncio.run(test_async_memory())