#!/usr/bin/env python3
"""
Test script to verify connection pooling and reuse
"""
import asyncio
import sys
import os
import logging
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from src.mcp.mcp_client_pool import MCPClientPool

async def test_connection_reuse():
    """Test that warmed connections are properly reused"""
    print("Testing MCP Connection Pooling and Reuse")
    print("=" * 50)
    
    # Create pool
    pool = MCPClientPool(max_connections=5)
    
    # Initialize pool (this should pre-warm connections)
    print("\n1. Initializing pool with pre-warmed connections...")
    await pool.initialize()
    
    # Check pool stats
    stats = pool.get_stats()
    print(f"\nPool stats after initialization:")
    print(f"  Total connections: {stats['total_connections']}")
    print(f"  Available: {stats['available']}")
    print(f"  In use: {stats['in_use']}")
    print(f"  Connection details: {stats['connection_details']}")
    
    # Simulate requests from different phone numbers
    phone_numbers = [
        "+1234567890",
        "+9876543210",
        "+5555555555"
    ]
    
    print("\n2. Testing connection reuse with different phone numbers...")
    for i, phone in enumerate(phone_numbers):
        print(f"\n  Request {i+1} from {phone}:")
        
        async with pool.get_connection(phone) as client:
            # Check if connection was reused
            was_reused = getattr(client, '_was_reused', False)
            acquisition_time = getattr(client, '_acquisition_time_seconds', 0)
            connection_id = getattr(client, '_connection_id', 'unknown')
            
            print(f"    Connection ID: {connection_id}")
            print(f"    Was reused: {was_reused}")
            print(f"    Acquisition time: {acquisition_time:.3f}s")
            
            # Quick test call
            try:
                result = await client.call_tool("get_cloth_product", {"max_results": 1})
                print(f"    Tool call successful: {len(result.get('cloths', [])) if result else 0} items")
            except Exception as e:
                print(f"    Tool call failed: {e}")
        
        # Show pool stats after each request
        stats = pool.get_stats()
        print(f"  Pool stats after request:")
        print(f"    Total: {stats['total_connections']}, Available: {stats['available']}, In use: {stats['in_use']}")
    
    # Test concurrent requests
    print("\n3. Testing concurrent requests...")
    async def make_request(phone, idx):
        async with pool.get_connection(phone) as client:
            was_reused = getattr(client, '_was_reused', False)
            print(f"  Concurrent request {idx} from {phone}: reused={was_reused}")
            await asyncio.sleep(0.1)  # Simulate some work
    
    # Create concurrent tasks
    tasks = []
    for i in range(6):  # More than pool size to test limits
        phone = f"+concurrent{i}"
        tasks.append(make_request(phone, i))
    
    await asyncio.gather(*tasks, return_exceptions=True)
    
    # Final stats
    print("\n4. Final pool statistics:")
    stats = pool.get_stats()
    print(f"  Total connections: {stats['total_connections']}")
    print(f"  Connection details:")
    for phone, details in stats['connection_details'].items():
        print(f"    {phone}: age={details['age_seconds']:.1f}s, requests={details['request_count']}, in_use={details['in_use']}")
    
    # Cleanup
    await pool.close()
    print("\nTest completed!")

if __name__ == "__main__":
    asyncio.run(test_connection_reuse())