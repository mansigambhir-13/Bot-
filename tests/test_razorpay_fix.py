#!/usr/bin/env python3
"""
Test script to verify Razorpay schema fix
"""

import asyncio
import os
import sys
import logging
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test_mcp_client():
    """Test the MCP client with Razorpay integration"""
    from src.mcp.clothing_mcp_client import ClothingMCPClient
    
    print("Testing MCP Client with Razorpay integration...")
    print("=" * 60)
    
    client = ClothingMCPClient()
    
    try:
        # Initialize the client
        print("Initializing MCP client...")
        await client.initialize()
        print("✓ Client initialized successfully")
        
        # Check available tools
        tools = await client._get_available_tools()
        print(f"\n✓ Found {len(tools)} tools")
        
        # Show tools by server
        if client.server_manager:
            status = client.server_manager.get_server_status()
            print("\nConnected servers:")
            for server_name, info in status['connected_servers'].items():
                print(f"  - {info['name']}: {info['tools_count']} tools")
                
            # Check for problematic tools
            print("\nChecking for problematic Razorpay tools...")
            razorpay_tools = status['tool_mapping'].get('razorpay', [])
            problematic = ['fetch_all_instant_settlements', 'fetch_instant_settlement_with_id', 
                          'create_instant_settlement', 'fetch_settlement_recon_details']
            
            filtered_out = [tool for tool in problematic if tool in razorpay_tools]
            if filtered_out:
                print(f"  ⚠️  Found problematic tools that should be filtered: {filtered_out}")
            else:
                print("  ✓ Problematic tools properly filtered out")
        
        # Test a simple query
        print("\nTesting query processing...")
        result = await client.process_query(
            query="Hi, show me some clothes",
            phone_number="+918810757656",
            uploaded_images=[]
        )
        
        if "error" not in str(result):
            print("✓ Query processed successfully")
            print(f"Response: {result.get('text', '')[:100]}...")
        else:
            print(f"✗ Query failed: {result}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        await client.cleanup()
        print("\n✓ Cleanup complete")

async def test_without_razorpay():
    """Test with Razorpay disabled"""
    print("\n" + "=" * 60)
    print("Testing with Razorpay disabled...")
    print("=" * 60)
    
    # Temporarily disable Razorpay
    os.environ["DISABLE_RAZORPAY_MCP"] = "true"
    
    from src.mcp.clothing_mcp_client import ClothingMCPClient
    
    client = ClothingMCPClient()
    
    try:
        await client.initialize()
        print("✓ Client initialized without Razorpay")
        
        if client.server_manager:
            status = client.server_manager.get_server_status()
            print(f"Connected servers: {list(status['connected_servers'].keys())}")
    except Exception as e:
        print(f"✗ Error: {e}")
    finally:
        await client.cleanup()
        # Reset environment
        os.environ.pop("DISABLE_RAZORPAY_MCP", None)

if __name__ == "__main__":
    print("Razorpay Schema Fix Test")
    print("=" * 60)
    
    # Run tests
    asyncio.run(test_mcp_client())
    
    # Optional: Test without Razorpay
    # asyncio.run(test_without_razorpay())