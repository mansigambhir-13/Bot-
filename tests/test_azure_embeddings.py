#!/usr/bin/env python3
"""
Test Azure OpenAI embeddings speed vs Hugging Face
"""

import asyncio
import time
import os
import sys
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Test with Azure OpenAI embeddings
os.environ["EMBEDDING_PROVIDER"] = "azure_openai"

from src.memory.mem0_manager import mem0_manager

async def test_embedding_speed():
    """Test embedding speed with Azure OpenAI"""
    print("\n=== Testing Azure OpenAI Embeddings (text-embedding-3-large) ===\n")
    
    # Initialize Mem0
    print("1. Initializing Mem0 with Azure OpenAI embeddings...")
    start_time = time.time()
    initialized = await mem0_manager.initialize()
    init_time = time.time() - start_time
    
    if not initialized:
        print("   [ERROR] Failed to initialize Mem0")
        return
    
    print(f"   Initialization time: {init_time:.2f} seconds")
    
    # Test adding memories
    test_messages = [
        ("I love blue shirts in size L", "Here are some blue shirts in size L for you"),
        ("I prefer cotton fabric", "Cotton is a great choice for comfort"),
        ("My budget is around 1500", "I'll show you options within your budget"),
        ("I need formal wear for office", "Let me show you our formal collection"),
        ("I like slim fit shirts", "Slim fit shirts look great")
    ]
    
    print("\n2. Testing memory storage speed...")
    total_time = 0
    
    for i, (user_msg, bot_msg) in enumerate(test_messages):
        start_time = time.time()
        memory_id = await mem0_manager.add_conversation_memory(
            user_id="+1234567890",
            user_message=user_msg,
            bot_response=bot_msg,
            metadata={"test": True, "index": i}
        )
        elapsed = time.time() - start_time
        total_time += elapsed
        print(f"   Message {i+1}: {elapsed:.3f} seconds - {'SUCCESS' if memory_id else 'FAILED'}")
    
    avg_time = total_time / len(test_messages)
    print(f"\n   Average time per message: {avg_time:.3f} seconds")
    print(f"   Total time for {len(test_messages)} messages: {total_time:.3f} seconds")
    
    # Test retrieval speed
    print("\n3. Testing memory retrieval speed...")
    start_time = time.time()
    context = await mem0_manager.get_user_context("+1234567890", limit=20)
    retrieval_time = time.time() - start_time
    
    print(f"   Retrieval time: {retrieval_time:.3f} seconds")
    print(f"   Memories retrieved: {len(context.get('memories', []))}")
    
    # Test search speed
    print("\n4. Testing search speed...")
    start_time = time.time()
    search_results = await mem0_manager.search_similar_products(
        user_id="+1234567890",
        product_description="blue cotton shirt",
        limit=5
    )
    search_time = time.time() - start_time
    
    print(f"   Search time: {search_time:.3f} seconds")
    print(f"   Results found: {len(search_results)}")
    
    print("\n=== Performance Summary ===")
    print(f"Embedding Provider: Azure OpenAI (text-embedding-3-large)")
    print(f"Initialization: {init_time:.2f}s")
    print(f"Avg Storage: {avg_time:.3f}s per message")
    print(f"Retrieval: {retrieval_time:.3f}s")
    print(f"Search: {search_time:.3f}s")
    print(f"\nNote: Azure OpenAI embeddings should be significantly faster than local Hugging Face models")

async def main():
    """Run embedding speed test"""
    await test_embedding_speed()

if __name__ == "__main__":
    asyncio.run(main())