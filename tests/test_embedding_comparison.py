#!/usr/bin/env python3
"""
Compare embedding speed: Azure OpenAI vs Hugging Face
"""

import asyncio
import time
import os
import sys
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_embeddings(provider: str):
    """Test embedding speed for a specific provider"""
    # Set the provider
    os.environ["EMBEDDING_PROVIDER"] = provider
    
    # Need to reload the modules to pick up new env vars
    import importlib
    import src.core.mem0_config
    import src.memory.mem0_manager
    
    importlib.reload(src.core.mem0_config)
    importlib.reload(src.memory.mem0_manager)
    
    from src.memory.mem0_manager import Mem0Manager
    
    # Create new instance for this test
    manager = Mem0Manager()
    
    print(f"\n=== Testing {provider.upper()} Embeddings ===\n")
    
    # Initialize
    print(f"1. Initializing Mem0 with {provider}...")
    start_time = time.time()
    initialized = await manager.initialize()
    init_time = time.time() - start_time
    
    if not initialized:
        print(f"   [ERROR] Failed to initialize Mem0 with {provider}")
        return None
    
    print(f"   Initialization time: {init_time:.2f} seconds")
    
    # Test adding a single memory
    print("\n2. Testing single memory storage...")
    start_time = time.time()
    memory_id = await manager.add_conversation_memory(
        user_id=f"+test_{provider}",
        user_message="I prefer blue cotton shirts in size L",
        bot_response="Here are blue cotton shirts in size L",
        metadata={"provider": provider}
    )
    storage_time = time.time() - start_time
    
    print(f"   Storage time: {storage_time:.3f} seconds - {'SUCCESS' if memory_id else 'FAILED'}")
    
    return {
        "provider": provider,
        "init_time": init_time,
        "storage_time": storage_time,
        "success": bool(memory_id)
    }

async def main():
    """Compare embedding providers"""
    print("Embedding Speed Comparison: Azure OpenAI vs Hugging Face")
    print("=" * 60)
    
    # Test both providers
    azure_results = await test_embeddings("azure_openai")
    hf_results = await test_embeddings("huggingface")
    
    # Display comparison
    print("\n" + "=" * 60)
    print("PERFORMANCE COMPARISON")
    print("=" * 60)
    
    if azure_results and hf_results:
        print(f"\nInitialization Time:")
        print(f"  Azure OpenAI:  {azure_results['init_time']:.2f}s")
        print(f"  Hugging Face:  {hf_results['init_time']:.2f}s")
        print(f"  Speedup:       {hf_results['init_time']/azure_results['init_time']:.1f}x faster")
        
        print(f"\nStorage Time (per message):")
        print(f"  Azure OpenAI:  {azure_results['storage_time']:.3f}s")
        print(f"  Hugging Face:  {hf_results['storage_time']:.3f}s")
        print(f"  Speedup:       {hf_results['storage_time']/azure_results['storage_time']:.1f}x faster")
        
        print(f"\nRecommendation:")
        if azure_results['storage_time'] < hf_results['storage_time']:
            speedup = hf_results['storage_time'] / azure_results['storage_time']
            print(f"  Use Azure OpenAI - it's {speedup:.1f}x faster for embeddings!")
        else:
            print(f"  Hugging Face is faster, but Azure OpenAI has other advantages")
    
    # Reset to Azure OpenAI for production use
    os.environ["EMBEDDING_PROVIDER"] = "azure_openai"
    print("\n[INFO] Environment reset to use Azure OpenAI embeddings")

if __name__ == "__main__":
    asyncio.run(main())