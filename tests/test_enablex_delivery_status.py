#!/usr/bin/env python3
"""
Test EnableX delivery status and check what's happening with images
"""
import os
import asyncio
import httpx
import base64
from dotenv import load_dotenv
import json
from datetime import datetime

load_dotenv()

async def send_and_check_status(payload_name, payload):
    """Send message and check its status"""
    app_id = os.getenv("ENABLEX_APP_ID")
    app_key = os.getenv("ENABLEX_APP_KEY")
    
    url = "https://api.enablex.io/whatsapp/v1/messages"
    
    # Create auth header
    auth_string = f"{app_id}:{app_key}"
    auth_bytes = auth_string.encode('utf-8')
    auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
    
    headers = {
        "Authorization": f"Basic {auth_b64}",
        "Content-Type": "application/json"
    }
    
    print(f"\n📤 Sending: {payload_name}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    async with httpx.AsyncClient() as client:
        try:
            # Send message
            response = await client.post(
                url,
                json=payload,
                headers=headers
            )
            
            print(f"Status: {response.status_code}")
            response_data = response.json()
            print(f"Response: {json.dumps(response_data, indent=2)}")
            
            if response.status_code == 200 and "message_id" in response_data:
                message_id = response_data["message_id"]
                print(f"✅ Message ID: {message_id}")
                
                # Wait a bit for processing
                await asyncio.sleep(5)
                
                # Try to get message status (if EnableX provides such endpoint)
                # Note: This is hypothetical - EnableX might not have this endpoint
                status_url = f"https://api.enablex.io/whatsapp/v1/messages/{message_id}"
                
                try:
                    status_response = await client.get(
                        status_url,
                        headers=headers
                    )
                    
                    if status_response.status_code == 200:
                        print(f"Message Status: {status_response.text}")
                    else:
                        print(f"Status check returned: {status_response.status_code}")
                except:
                    print("Status endpoint not available")
                    
            else:
                print("❌ Failed to send")
                
        except Exception as e:
            print(f"❌ Error: {e}")

async def test_simple_formats():
    """Test the simplest possible formats"""
    to_number = "918810757656"
    from_number = "919599425455"
    
    # Public test image that definitely works
    test_images = [
        "https://upload.wikimedia.org/wikipedia/commons/thumb/4/47/PNG_transparency_demonstration_1.png/240px-PNG_transparency_demonstration_1.png",
        "https://objectstore.e2enetworks.net/cloths-data/clothes/DRS003.jpg",
        "https://www.w3schools.com/w3css/img_lights.jpg"
    ]
    
    for img_url in test_images:
        print(f"\n{'='*60}")
        print(f"Testing with image: {img_url}")
        
        # Simplest possible format
        payload = {
            "to": to_number,
            "from": from_number,
            "type": "image",
            "image": {
                "link": img_url
            }
        }
        
        await send_and_check_status(f"Simple image - {img_url[:30]}...", payload)
        
        # With caption
        payload_with_caption = {
            "to": to_number,
            "from": from_number,
            "type": "image",
            "image": {
                "link": img_url,
                "caption": f"Test at {datetime.now().strftime('%H:%M:%S')}"
            }
        }
        
        await send_and_check_status(f"Image with caption - {img_url[:30]}...", payload_with_caption)

async def test_different_number_formats():
    """Test different phone number formats"""
    test_numbers = [
        "918810757656",      # Without +
        "+918810757656",     # With +
        "91 8810757656",     # With space
        "91-8810-757656"     # With dashes
    ]
    
    from_number = "919599425455"
    
    for number in test_numbers:
        payload = {
            "to": number,
            "from": from_number,
            "type": "text",
            "text": {
                "body": f"Testing number format: {number}"
            }
        }
        
        await send_and_check_status(f"Number format: {number}", payload)

async def main():
    """Run all tests"""
    print("🧪 EnableX Delivery Status Test\n")
    
    # Test simple formats first
    await test_simple_formats()
    
    # Test number formats
    print(f"\n{'='*60}")
    print("Testing different number formats...")
    await test_different_number_formats()

if __name__ == "__main__":
    asyncio.run(main())