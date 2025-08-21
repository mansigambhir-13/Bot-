#!/usr/bin/env python3
"""
Test script for Twilio webhook order confirmation integration
"""

import asyncio
import httpx
import json
from datetime import datetime

# Test payload for order confirmation
TEST_ORDER_CONFIRMATION = {
    "phone_number": "+919876543210",
    "payment_id": "pay_test123456",
    "amount": 2500.0,
    "order_details": {
        "payment_method": "razorpay",
        "razorpay_order_id": "order_test789",
        "selected_items": [
            {
                "id": "item_1",
                "name": "Blue Cotton T-Shirt",
                "price": 1200.0,
                "size": "M",
                "quantity": 1
            },
            {
                "id": "item_2", 
                "name": "Black Jeans",
                "price": 1300.0,
                "size": "32",
                "quantity": 1
            }
        ],
        "delivery_address": "Delhi",
        "customer_name": "Test User",
        "timestamp": datetime.now().isoformat()
    }
}

async def test_order_confirmation_endpoint():
    """Test the Twilio webhook order confirmation endpoint"""
    
    twilio_webhook_url = "http://localhost:8001"
    endpoint = f"{twilio_webhook_url}/webhook/order-confirmation"
    
    print(f"Testing order confirmation endpoint: {endpoint}")
    print(f"Payload: {json.dumps(TEST_ORDER_CONFIRMATION, indent=2)}")
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                endpoint,
                json=TEST_ORDER_CONFIRMATION,
                timeout=30.0
            )
            
            print(f"\nResponse Status: {response.status_code}")
            print(f"Response Body: {response.text}")
            
            if response.status_code == 200:
                print("✅ Order confirmation test PASSED")
                return True
            else:
                print("❌ Order confirmation test FAILED")
                return False
                
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        return False

async def test_health_endpoint():
    """Test the health endpoint"""
    
    twilio_webhook_url = "http://localhost:8001"
    endpoint = f"{twilio_webhook_url}/health"
    
    print(f"Testing health endpoint: {endpoint}")
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(endpoint, timeout=10.0)
            
            print(f"Health Status: {response.status_code}")
            print(f"Health Response: {response.text}")
            
            if response.status_code == 200:
                print("✅ Health check PASSED")
                return True
            else:
                print("❌ Health check FAILED")
                return False
                
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("🧪 Testing Twilio Webhook Integration")
    print("=" * 50)
    
    # Test health endpoint first
    health_ok = await test_health_endpoint()
    print()
    
    if health_ok:
        # Test order confirmation endpoint
        order_ok = await test_order_confirmation_endpoint()
        print()
        
        if order_ok:
            print("🎉 All tests PASSED!")
        else:
            print("💥 Order confirmation test FAILED!")
    else:
        print("💥 Health check FAILED - skipping other tests")

if __name__ == "__main__":
    asyncio.run(main())
