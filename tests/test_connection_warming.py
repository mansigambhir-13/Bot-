"""
Test script for connection warming functionality
"""
import asyncio
import time
import httpx
import json
from datetime import datetime


async def test_warming():
    """Test connection warming and measure performance improvements"""
    base_url = "http://localhost:8000"
    
    print("Testing Connection Warming...")
    print("=" * 50)
    
    # 1. Check health endpoint
    print("\n1. Checking health endpoint...")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{base_url}/health")
        if response.status_code == 200:
            health_data = response.json()
            print(f"✓ Health check passed")
            print(f"  - Services: {health_data['services']}")
            
            if 'warming_stats' in health_data:
                stats = health_data['warming_stats']
                print(f"\n  Warming Statistics:")
                print(f"  - Enabled: {stats['enabled']}")
                print(f"  - MCP connections warmed: {stats['stats']['mcp_connections_warmed']}")
                print(f"  - OpenAI warmed: {stats['stats']['openai_warmed']}")
                print(f"  - Last keep-alive: {stats['stats']['last_keep_alive']}")
                print(f"  - Config: {stats['config']}")
            
            if 'openai_stats' in health_data:
                stats = health_data['openai_stats']
                print(f"\n  OpenAI Manager Statistics:")
                print(f"  - Shared enabled: {stats['shared_enabled']}")
                print(f"  - Pool size: {stats['pool_size']}")
                print(f"  - Async requests: {stats['async_requests']}")
                print(f"  - Sync requests: {stats['sync_requests']}")
        else:
            print(f"✗ Health check failed: {response.status_code}")
    
    # 2. Test cold start vs warm start
    print("\n\n2. Testing message processing times...")
    print("   (Comparing cold vs warm connections)")
    
    test_messages = [
        "Hi",  # Simple greeting
        "Show me shirts",  # Product query
        "I want to try on the blue shirt"  # Complex query
    ]
    
    for i, message in enumerate(test_messages):
        print(f"\n   Test {i+1}: '{message}'")
        
        # Send test message
        async with httpx.AsyncClient(timeout=30.0) as client:
            start_time = time.time()
            
            form_data = {
                "From": "whatsapp:+1234567890",
                "To": "whatsapp:+0987654321",
                "Body": message
            }
            
            try:
                response = await client.post(
                    f"{base_url}/twilio/whatsapp/webhook",
                    data=form_data
                )
                
                elapsed = time.time() - start_time
                
                if response.status_code == 200:
                    print(f"   ✓ Response time: {elapsed:.2f}s")
                else:
                    print(f"   ✗ Failed: {response.status_code}")
            except Exception as e:
                print(f"   ✗ Error: {e}")
        
        # Wait between tests
        await asyncio.sleep(2)
    
    # 3. Check connection reuse
    print("\n\n3. Checking connection reuse...")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{base_url}/health")
        if response.status_code == 200:
            health_data = response.json()
            
            if 'mcp_pool_stats' in health_data:
                pool_stats = health_data['mcp_pool_stats']
                print(f"   MCP Pool Statistics:")
                print(f"   - Total connections: {pool_stats['total_connections']}")
                print(f"   - In use: {pool_stats['in_use']}")
                print(f"   - Available: {pool_stats['available']}")
                
                if 'connection_details' in pool_stats:
                    print(f"\n   Connection Details:")
                    for phone, details in pool_stats['connection_details'].items():
                        print(f"   - {phone}: age={details['age_seconds']}s, requests={details['request_count']}")
    
    print("\n" + "=" * 50)
    print("Connection warming test completed!")


async def monitor_warming():
    """Monitor warming statistics in real-time"""
    base_url = "http://localhost:8000"
    
    print("Monitoring Connection Warming (Ctrl+C to stop)...")
    print("=" * 50)
    
    try:
        while True:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{base_url}/health")
                if response.status_code == 200:
                    health_data = response.json()
                    
                    # Clear screen (works on most terminals)
                    print("\033[2J\033[H")
                    
                    print(f"Connection Warming Monitor - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                    print("=" * 50)
                    
                    # Service status
                    print("\nService Status:")
                    for service, status in health_data['services'].items():
                        status_icon = "✓" if status else "✗"
                        print(f"  {status_icon} {service}")
                    
                    # Warming stats
                    if 'warming_stats' in health_data and health_data['warming_stats']['enabled']:
                        stats = health_data['warming_stats']['stats']
                        config = health_data['warming_stats']['config']
                        
                        print(f"\nWarming Status:")
                        print(f"  - MCP connections warmed: {stats['mcp_connections_warmed']}/{config['warm_count']}")
                        print(f"  - OpenAI warmed: {'✓' if stats['openai_warmed'] else '✗'}")
                        
                        if stats['last_keep_alive']:
                            print(f"  - Last keep-alive: {stats['last_keep_alive']}")
                        
                        if stats['errors']:
                            print(f"\n  Recent Errors:")
                            for error in stats['errors'][-5:]:  # Show last 5 errors
                                print(f"    - [{error['time']}] {error['service']}: {error['error']}")
                    
                    # MCP Pool stats
                    if 'mcp_pool_stats' in health_data:
                        pool = health_data['mcp_pool_stats']
                        print(f"\nMCP Connection Pool:")
                        print(f"  - Connections: {pool['total_connections']}/{pool['max_connections']}")
                        print(f"  - In use: {pool['in_use']}")
                        print(f"  - Available: {pool['available']}")
                    
                    # OpenAI stats
                    if 'openai_stats' in health_data:
                        openai = health_data['openai_stats']
                        print(f"\nOpenAI Manager:")
                        print(f"  - Pool size: {openai['pool_size']}")
                        print(f"  - Total requests: {openai['async_requests'] + openai['sync_requests']}")
            
            await asyncio.sleep(5)  # Update every 5 seconds
            
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped.")


async def main():
    """Main entry point"""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "monitor":
        await monitor_warming()
    else:
        await test_warming()


if __name__ == "__main__":
    asyncio.run(main())