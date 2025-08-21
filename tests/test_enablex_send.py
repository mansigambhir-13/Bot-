#!/usr/bin/env python3
"""
Test EnableX WhatsApp sending functionality
"""
import os
import asyncio
import httpx
import base64
from dotenv import load_dotenv
import json

load_dotenv()

async def test_text_message():
    """Test sending a text message"""
    print("Testing EnableX text message...")
    
    app_id = os.getenv("ENABLEX_APP_ID")
    app_key = os.getenv("ENABLEX_APP_KEY")
    from_number = os.getenv("ENABLEX_WHATSAPP_NUMBER")
    
    if not all([app_id, app_key, from_number]):
        print("❌ Missing EnableX credentials")
        return
    
    # Test number - replace with your test number
    to_number = "918810757656"  # Remove + if present
    
    url = "https://api.enablex.io/whatsapp/v1/messages"
    
    # Create auth header
    auth_string = f"{app_id}:{app_key}"
    auth_bytes = auth_string.encode('utf-8')
    auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
    
    headers = {
        "Authorization": f"Basic {auth_b64}",
        "Content-Type": "application/json"
    }
    
    # Try different payload formats
    payloads = [
        {
            "name": "Basic format",
            "payload": {
                "to": to_number,
                "type": "text",
                "text": {
                    "body": "Test message from bot"
                }
            }
        },
        {
            "name": "With from number",
            "payload": {
                "to": to_number,
                "from": from_number,
                "type": "text",
                "text": {
                    "body": "Test message with from number"
                }
            }
        },
        {
            "name": "With messaging_product",
            "payload": {
                "to": to_number,
                "type": "text",
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "text": {
                    "body": "Test message with product field"
                }
            }
        }
    ]
    
    async with httpx.AsyncClient() as client:
        for test in payloads:
            print(f"\n📤 Testing: {test['name']}")
            print(f"Payload: {json.dumps(test['payload'], indent=2)}")
            
            try:
                response = await client.post(
                    url,
                    json=test['payload'],
                    headers=headers
                )
                
                print(f"Status: {response.status_code}")
                print(f"Response: {response.text}")
                
                if response.status_code in [200, 201]:
                    print("✅ Success!")
                else:
                    print("❌ Failed")
                    
            except Exception as e:
                print(f"❌ Error: {e}")

async def test_image_message():
    """Test sending an image message"""
    print("\n\nTesting EnableX image message...")
    
    app_id = os.getenv("ENABLEX_APP_ID")
    app_key = os.getenv("ENABLEX_APP_KEY")
    from_number = os.getenv("ENABLEX_WHATSAPP_NUMBER")
    
    to_number = "918810757656"
    
    url = "https://api.enablex.io/whatsapp/v1/messages"
    
    # Create auth header
    auth_string = f"{app_id}:{app_key}"
    auth_bytes = auth_string.encode('utf-8')
    auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
    
    headers = {
        "Authorization": f"Basic {auth_b64}",
        "Content-Type": "application/json"
    }
    
    # Test image URLs
    test_urls = [
        "https://via.placeholder.com/300x300.png",
        "https://objectstore.e2enetworks.net/cloths-data/clothes/DRS003.jpg"
    ]
    
    # Try different image payload formats
    for image_url in test_urls:
        print(f"\n🔗 Testing with URL: {image_url}")
        
        payloads = [
            {
                "name": "Basic image format",
                "payload": {
                    "to": to_number,
                    "type": "image",
                    "image": {
                        "link": image_url,
                        "caption": "Test image from bot"
                    }
                }
            },
            {
                "name": "With from number",
                "payload": {
                    "to": to_number,
                    "from": from_number,
                    "type": "image",
                    "image": {
                        "link": image_url,
                        "caption": "Test image with from number"
                    }
                }
            }
        ]
    
        async with httpx.AsyncClient() as client:
            for test in payloads:
                print(f"\n📷 Testing: {test['name']}")
                print(f"Payload: {json.dumps(test['payload'], indent=2)}")
                
                try:
                    response = await client.post(
                        url,
                        json=test['payload'],
                        headers=headers
                    )
                    
                    print(f"Status: {response.status_code}")
                    print(f"Response: {response.text}")
                    
                    if response.status_code in [200, 201]:
                        print("✅ Success!")
                        # Add a small delay between requests
                        await asyncio.sleep(2)
                    else:
                        print("❌ Failed")
                        
                except Exception as e:
                    print(f"❌ Error: {e}")

async def main():
    """Run all tests"""
    await test_text_message()
    await test_image_message()

if __name__ == "__main__":
    asyncio.run(main())