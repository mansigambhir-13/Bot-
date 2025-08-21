#!/usr/bin/env python3
"""
Test script to verify connection optimization improvements
"""
import requests
import time
import json

def test_enablex_webhook_performance():
    """Test the EnableX webhook with connection optimization"""
    print("Testing EnableX Webhook Performance with Connection Optimization")
    print("=" * 60)
    
    url = "http://localhost:8000/enablex"
    
    # Test messages
    test_messages = [
        {
            "message": "Show me some red shirts",
            "from": "918810757656"
        },
        {
            "message": "I want blue jeans",
            "from": "918810757657"  # Different number to test reuse
        },
        {
            "message": "Show cotton fabrics",
            "from": "918810757658"  # Another different number
        }
    ]
    
    print("\nSending test messages to check connection reuse...")
    print("(Watch the server logs for 'Reusing warmed connection' messages)\n")
    
    for i, test_data in enumerate(test_messages):
        print(f"\nTest {i+1}: From {test_data['from']}")
        print(f"Message: {test_data['message']}")
        
        # Prepare webhook data
        webhook_data = {
            "type": "message",
            "message": {
                "from": test_data["from"],
                "text": test_data["message"],
                "id": f"test_msg_{i}_{int(time.time())}"
            }
        }
        
        # Send request
        start_time = time.time()
        try:
            response = requests.post(url, json=webhook_data)
            elapsed = time.time() - start_time
            
            print(f"Response time: {elapsed:.2f}s")
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                print("Success!")
            else:
                print(f"Error: {response.text}")
                
        except Exception as e:
            print(f"Request failed: {e}")
        
        # Small delay between requests
        if i < len(test_messages) - 1:
            time.sleep(1)
    
    print("\n" + "=" * 60)
    print("Test completed!")
    print("\nExpected behavior:")
    print("1. First request might take longer (no reuse)")
    print("2. Subsequent requests should show 'Reusing warmed connection' in server logs")
    print("3. Response times should be faster after first request")
    print("\nCheck the server logs for:")
    print("- 'Pre-warmed X connections' at startup")
    print("- 'Available connections: [_warm_0, _warm_1, ...]' for each request")
    print("- 'Reusing warmed connection from _warm_X for 91881075765X'")

if __name__ == "__main__":
    test_enablex_webhook_performance()