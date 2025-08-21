#!/usr/bin/env python3
"""
Test script to verify personalization performance improvements
"""

import asyncio
import time
import logging
from datetime import datetime, timezone

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_personalization_loading():
    """Test the performance of personalization loading"""
    try:
        # Import after logging is configured
        from src.core.session_manager import SessionManager
        from src.services.personalization_service import PersonalizationService
        
        # Initialize session manager
        session_manager = SessionManager()
        
        # Test phone number
        test_phone = "+1234567890"
        
        # Clear any existing session
        await session_manager.clear_session(test_phone)
        logger.info(f"Cleared existing session for {test_phone}")
        
        # Measure time to create new session with personalization
        logger.info("Testing session creation with personalization...")
        start_time = time.time()
        
        # This should trigger personalization loading
        session = await session_manager.get_or_create_session(test_phone)
        
        end_time = time.time()
        elapsed = end_time - start_time
        
        logger.info(f"Session creation completed in {elapsed:.3f} seconds")
        
        # Check if personalization was loaded
        if session.get("personalization_loaded"):
            logger.info("Personalization was successfully loaded")
            logger.info(f"Personalization timestamp: {session.get('personalization_timestamp')}")
            if session.get("personalization_summary"):
                logger.info(f"Personalization summary: {session['personalization_summary']}")
        else:
            logger.warning("Personalization was not loaded")
        
        # Test subsequent access (should be fast from Redis)
        logger.info("\nTesting subsequent session access...")
        start_time = time.time()
        
        cached_session = await session_manager.get_session(test_phone)
        
        end_time = time.time()
        elapsed = end_time - start_time
        
        logger.info(f"Cached session retrieval completed in {elapsed:.3f} seconds")
        
        # Test personalization service directly
        logger.info("\nTesting personalization service directly...")
        personalization_service = PersonalizationService(session_manager)
        
        start_time = time.time()
        context = await personalization_service.get_personalized_context(test_phone)
        end_time = time.time()
        elapsed = end_time - start_time
        
        logger.info(f"get_personalized_context completed in {elapsed:.3f} seconds")
        logger.info(f"Personalization ready: {context.get('personalization_ready')}")
        
        return True
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

async def benchmark_mem0_operations():
    """Benchmark individual Mem0 operations"""
    try:
        from src.memory.mem0_manager import mem0_manager
        
        logger.info("\nBenchmarking Mem0 operations...")
        
        # Initialize Mem0
        start = time.time()
        initialized = await mem0_manager.initialize()
        elapsed = time.time() - start
        logger.info(f"Mem0 initialization: {elapsed:.3f}s")
        
        if not initialized:
            logger.error("Failed to initialize Mem0")
            return
        
        test_user = "benchmark_user"
        
        # Test get_user_context (empty user)
        start = time.time()
        context = await mem0_manager.get_user_context(test_user, limit=10)
        elapsed = time.time() - start
        logger.info(f"get_user_context (empty): {elapsed:.3f}s")
        
        # Add some test memories
        logger.info("\nAdding test memories...")
        for i in range(3):
            start = time.time()
            await mem0_manager.add_conversation_memory(
                user_id=test_user,
                user_message=f"Test message {i}",
                bot_response=f"Test response {i}",
                metadata={"test": True, "index": i}
            )
            elapsed = time.time() - start
            logger.info(f"add_conversation_memory {i}: {elapsed:.3f}s")
        
        # Test get_user_context with data
        start = time.time()
        context = await mem0_manager.get_user_context(test_user, limit=10)
        elapsed = time.time() - start
        logger.info(f"get_user_context (with data): {elapsed:.3f}s")
        logger.info(f"Retrieved {len(context.get('memories', []))} memories")
        
        # Test search
        start = time.time()
        context = await mem0_manager.get_user_context(test_user, query="Test message", limit=5)
        elapsed = time.time() - start
        logger.info(f"get_user_context (with search): {elapsed:.3f}s")
        
        # Test personalization summary
        start = time.time()
        summary = await mem0_manager.get_personalization_summary(test_user)
        elapsed = time.time() - start
        logger.info(f"get_personalization_summary: {elapsed:.3f}s")
        
    except Exception as e:
        logger.error(f"Benchmark failed: {e}")
        import traceback
        logger.error(traceback.format_exc())

async def main():
    """Run all tests"""
    logger.info("Starting personalization performance tests...")
    
    # Run personalization loading test
    success = await test_personalization_loading()
    
    if success:
        logger.info("\n" + "="*50)
        # Run Mem0 benchmarks
        await benchmark_mem0_operations()
    
    logger.info("\nTests completed!")
    
    # Cleanup
    try:
        from src.memory.mem0_manager import mem0_manager
        mem0_manager.cleanup()
    except:
        pass

if __name__ == "__main__":
    asyncio.run(main())