#!/usr/bin/env python3
"""Test script to verify parallel WhatsApp sending functionality"""

import asyncio
import os
import sys
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

from src.webhook.twilio_webhook_parallel import (
    send_whatsapp_message_parallel,
    send_messages_parallel,
    send_product_messages_optimized
)


async def test_single_message():
    """Test sending a single WhatsApp message"""
    print("\n=== Testing Single Message ===")
    
    # Get test phone number from env or use a default
    test_phone = os.getenv("TEST_PHONE_NUMBER", "+1234567890")
    
    result = await send_whatsapp_message_parallel(
        to_number=test_phone,
        message="Test message from parallel sender"
    )
    
    print(f"Single message result: {'SUCCESS' if result else 'FAILED'}")
    return result


async def test_multiple_messages():
    """Test sending multiple messages in parallel"""
    print("\n=== Testing Multiple Messages ===")
    
    test_phone = os.getenv("TEST_PHONE_NUMBER", "+1234567890")
    
    messages = [
        (test_phone, "Message 1: Hello!", None),
        (test_phone, "Message 2: How are you?", None),
        (test_phone, "Message 3: This is a test", None),
        (test_phone, "Message 4: Parallel sending works!", None)
    ]
    
    results = await send_messages_parallel(messages, max_concurrent=2)
    
    print(f"Multiple messages results:")
    print(f"  Total: {results['total']}")
    print(f"  Successful: {results['successful']}")
    print(f"  Failed: {results['failed']}")
    print(f"  Time: {results['time_seconds']:.2f}s")
    
    return results


async def test_product_messages():
    """Test sending product catalog messages"""
    print("\n=== Testing Product Messages ===")
    
    test_phone = os.getenv("TEST_PHONE_NUMBER", "+1234567890")
    
    intro_text = "Here are the products you requested:"
    
    products = [
        {
            "name": "Blue Cotton Shirt",
            "description": "- Size: Medium\n- Price: ₹999\n- In stock",
            "image_url": None  # Would normally have an image URL
        },
        {
            "name": "Black Jeans",
            "description": "- Size: 32\n- Price: ₹1499\n- Limited stock",
            "image_url": None
        }
    ]
    
    results = await send_product_messages_optimized(
        to_number=test_phone,
        intro_text=intro_text,
        products=products
    )
    
    print(f"Product messages results:")
    print(f"  Total: {results['total']}")
    print(f"  Successful: {results['successful']}")
    print(f"  Failed: {results['failed']}")
    print(f"  Time: {results['time_seconds']:.2f}s")
    
    return results


async def main():
    """Run all tests"""
    print("Starting WhatsApp Parallel Sending Tests")
    print("=" * 50)
    
    # Check for required environment variables
    required_vars = ["TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_NUMBER"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"ERROR: Missing required environment variables: {missing_vars}")
        print("Please set these in your .env file")
        return
    
    # Run tests
    try:
        # Test 1: Single message
        single_result = await test_single_message()
        
        # Small delay between tests
        await asyncio.sleep(2)
        
        # Test 2: Multiple messages
        multiple_results = await test_multiple_messages()
        
        # Small delay between tests
        await asyncio.sleep(2)
        
        # Test 3: Product messages
        product_results = await test_product_messages()
        
        print("\n" + "=" * 50)
        print("Test Summary:")
        print(f"- Single message: {'PASSED' if single_result else 'FAILED'}")
        print(f"- Multiple messages: {'PASSED' if multiple_results['successful'] > 0 else 'FAILED'}")
        print(f"- Product messages: {'PASSED' if product_results['successful'] > 0 else 'FAILED'}")
        
    except Exception as e:
        print(f"\nERROR during tests: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())