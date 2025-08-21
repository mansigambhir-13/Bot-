#!/usr/bin/env python3
"""
Simple test to check personalization loading performance
"""

import asyncio
import time
import logging
import os
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test_session_creation():
    """Test session creation with personalization"""
    from src.core.session_manager import SessionManager
    
    session_manager = SessionManager()
    test_phone = "+1234567890"
    
    # Clear existing session
    await session_manager.clear_session(test_phone)
    print(f"\nCreating new session for {test_phone}...")
    
    start = time.time()
    session = await session_manager.get_or_create_session(test_phone)
    elapsed = time.time() - start
    
    print(f"\nSession creation took: {elapsed:.3f} seconds")
    print(f"Personalization loaded: {session.get('personalization_loaded', False)}")
    
    if elapsed > 5:
        print("WARNING: Session creation took more than 5 seconds!")
    else:
        print("SUCCESS: Session creation completed within acceptable time!")
    
    return elapsed

async def main():
    """Run the test"""
    print("Testing personalization loading performance...")
    
    try:
        elapsed = await test_session_creation()
        
        # Run a second time to test cached access
        print("\n" + "="*50)
        print("Testing cached session access...")
        
        from src.core.session_manager import SessionManager
        session_manager = SessionManager()
        
        start = time.time()
        session = await session_manager.get_session("+1234567890")
        cached_time = time.time() - start
        
        print(f"Cached session access took: {cached_time:.3f} seconds")
        
        print("\n" + "="*50)
        print("Summary:")
        print(f"- Initial session creation: {elapsed:.3f}s")
        print(f"- Cached session access: {cached_time:.3f}s")
        
        if elapsed <= 2:
            print("\nEXCELLENT: Personalization loads in under 2 seconds!")
        elif elapsed <= 5:
            print("\nGOOD: Personalization loads within acceptable time.")
        else:
            print("\nNEEDS IMPROVEMENT: Personalization takes too long to load.")
            
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
    
    # Cleanup
    try:
        from src.memory.mem0_manager import mem0_manager
        mem0_manager.cleanup()
    except:
        pass

if __name__ == "__main__":
    asyncio.run(main())