#!/usr/bin/env python3
"""Debug script to test parallel sending implementation"""
import os
import sys
import asyncio
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv()

import structlog
logger = structlog.get_logger()

async def test_parallel_sending():
    """Test the parallel sending implementation"""
    
    # Check environment variables
    print("\n=== Checking Environment Variables ===")
    required_vars = ["TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_NUMBER"]
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {'*' * 10} (set)")
        else:
            print(f"❌ {var}: Not set")
    
    # Test import
    print("\n=== Testing Import ===")
    try:
        from src.webhook.twilio_webhook_parallel import (
            send_whatsapp_message_parallel,
            send_messages_parallel,
            send_product_messages_optimized
        )
        print("✅ Successfully imported all functions")
    except Exception as e:
        print(f"❌ Import error: {e}")
        return
    
    # Test sending a simple message
    print("\n=== Testing Single Message Send ===")
    test_number = "+919876543210"  # Replace with your test number
    
    try:
        # Call the function
        print(f"Calling send_whatsapp_message_parallel...")
        result = await send_whatsapp_message_parallel(
            test_number,
            "Test message from debug script",
            media_url=None,
            tracker=None
        )
        
        print(f"Result type: {type(result)}")
        print(f"Result: {result}")
        
        # Check if it's returning bool or dict
        if isinstance(result, bool):
            print("⚠️  Function is returning bool, but webhook expects dict")
        elif isinstance(result, dict):
            print("✅ Function returns dict as expected")
            print(f"   Success: {result.get('success')}")
            print(f"   Time: {result.get('time_seconds')}")
        
    except Exception as e:
        print(f"❌ Error calling function: {e}")
        import traceback
        traceback.print_exc()
    
    # Test product messages
    print("\n=== Testing Product Messages ===")
    test_products = [
        {
            "name": "Test Product 1",
            "description": "Test description",
            "image_url": "https://example.com/image1.jpg"
        }
    ]
    
    try:
        print(f"Calling send_product_messages_optimized...")
        result = await send_product_messages_optimized(
            test_number,
            "Here are your products:",
            test_products,
            tracker=None
        )
        
        print(f"Result type: {type(result)}")
        print(f"Result: {result}")
        
    except Exception as e:
        print(f"❌ Error calling product function: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🔍 Debugging Parallel Sending Implementation")
    asyncio.run(test_parallel_sending())