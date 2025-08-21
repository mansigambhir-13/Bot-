#!/usr/bin/env python3
"""
Test script to send sample images via EnableX WhatsApp API
"""

import os
import asyncio
import httpx
import base64
from dotenv import load_dotenv
import random
import time

# Load environment variables
load_dotenv()

# Sample images - all hosted on Azure Blob Storage with public access
SAMPLE_IMAGES = [
    # Fabric images (originally from Flickr)
    {
        "url": "https://customerconnect123.blob.core.windows.net/clothing-images/fabric_pattern_1.jpg",
        "description": "Image 1: Beautiful fabric pattern showcasing intricate design details"
    },
    {
        "url": "https://customerconnect123.blob.core.windows.net/clothing-images/fabric_textile_2.jpg",
        "description": "Image 2: Elegant textile with contemporary style and vibrant colors"
    },
    {
        "url": "https://customerconnect123.blob.core.windows.net/clothing-images/fabric_material_3.jpg",
        "description": "Image 3: Premium quality material with exceptional craftsmanship"
    },
    # Clothing images (originally from E2E)
    {
        "url": "https://customerconnect123.blob.core.windows.net/clothing-images/tshirt_TSH001.jpg",
        "description": "Image 4: Classic T-shirt design with comfortable fit and style"
    },
    {
        "url": "https://customerconnect123.blob.core.windows.net/clothing-images/shirt_SHT002.png",
        "description": "Image 5: Elegant shirt perfect for formal and casual occasions"
    },
    {
        "url": "https://customerconnect123.blob.core.windows.net/clothing-images/dress_DRS003.jpg",
        "description": "Image 6: Stunning dress with contemporary design and premium fabric"
    }
]

# You can set a specific recipient number here or pass it as argument
TEST_RECIPIENT = "+918810757656"  # Your test number


async def send_whatsapp_message(to_number: str, message: str, media_url: str = None):
    """Send WhatsApp message via EnableX with optional media"""
    try:
        app_id = os.getenv("ENABLEX_APP_ID")
        app_key = os.getenv("ENABLEX_APP_KEY")
        from_number = os.getenv("ENABLEX_WHATSAPP_NUMBER")
        
        if not all([app_id, app_key, from_number]):
            print("Error: Missing EnableX credentials. Please check your .env file")
            print(f"ENABLEX_APP_ID: {'Set' if app_id else 'Missing'}")
            print(f"ENABLEX_APP_KEY: {'Set' if app_key else 'Missing'}")
            print(f"ENABLEX_WHATSAPP_NUMBER: {'Set' if from_number else 'Missing'}")
            return False
        
        url = "https://api.enablex.io/whatsapp/v1/messages"
        
        # Create auth header
        auth_string = f"{app_id}:{app_key}"
        auth_bytes = auth_string.encode('utf-8')
        auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
        
        headers = {
            "Authorization": f"Basic {auth_b64}",
            "Content-Type": "application/json"
        }
        
        # Remove + prefix and ensure it's just numbers
        formatted_to = to_number.replace("+", "").strip()
        formatted_from = from_number.replace("+", "").strip()
        
        # Build payload
        if media_url:
            # Image message
            payload = {
                "to": formatted_to,
                "from": formatted_from,
                "type": "image",
                "image": {
                    "link": media_url,
                    "caption": message
                }
            }
            print(f"📸 Sending image message to {to_number}")
            print(f"   URL: {media_url}")
            print(f"   Caption: {message[:50]}...")
        else:
            # Text message
            payload = {
                "to": formatted_to,
                "from": formatted_from,
                "type": "text",
                "text": {
                    "body": message
                }
            }
            print(f"💬 Sending text message to {to_number}")
            print(f"   Message: {message[:50]}...")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers,
                timeout=30.0
            )
            
            if response.status_code in [200, 201]:
                print(f"✅ Message sent successfully! Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return True
            else:
                print(f"❌ Failed to send message. Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ Error sending message: {str(e)}")
        return False


async def test_send_images(recipient_number: str = None):
    """Test sending multiple images with descriptions"""
    
    # Use provided number or default
    to_number = recipient_number or TEST_RECIPIENT
    
    print(f"\n🚀 Starting EnableX WhatsApp Image Test")
    print(f"📱 Recipient: {to_number}")
    print(f"📸 Images to send: {len(SAMPLE_IMAGES)}")
    print("-" * 50)
    
    # First send an intro message
    intro_message = "Hello! Here are 3 sample fabric images for testing:"
    await send_whatsapp_message(to_number, intro_message)
    
    # Wait a bit between messages
    await asyncio.sleep(2)
    
    # Send each image with description
    for i, image_data in enumerate(SAMPLE_IMAGES, 1):
        print(f"\n📤 Sending image {i}/{len(SAMPLE_IMAGES)}...")
        
        success = await send_whatsapp_message(
            to_number,
            image_data["description"],
            image_data["url"]
        )
        
        if success:
            print(f"✅ Image {i} sent successfully!")
        else:
            print(f"❌ Failed to send image {i}")
        
        # Wait between messages to avoid rate limiting
        if i < len(SAMPLE_IMAGES):
            print("⏳ Waiting 3 seconds before next message...")
            await asyncio.sleep(3)
    
    print("\n✅ Test completed!")
    print("-" * 50)


async def test_random_descriptions(recipient_number: str = None):
    """Test sending images with random descriptions"""
    
    # Random descriptions
    random_descriptions = [
        "Check out this amazing fabric design! Perfect for your next project.",
        "Here's a stunning textile pattern that caught our attention.",
        "This beautiful fabric showcases premium quality and style.",
        "Elegant material with exceptional craftsmanship and detail.",
        "Contemporary design meets traditional excellence in this fabric.",
        "Discover the perfect blend of comfort and aesthetics.",
        "Premium collection piece featuring unique patterns.",
        "Sophisticated textile design for discerning customers.",
        "Exceptional quality fabric with vibrant colors.",
        "Timeless elegance captured in this beautiful material."
    ]
    
    # Use provided number or default
    to_number = recipient_number or TEST_RECIPIENT
    
    print(f"\n🎲 Starting Random Description Test")
    print(f"📱 Recipient: {to_number}")
    print("-" * 50)
    
    # Send each image with a random description
    for i, image_data in enumerate(SAMPLE_IMAGES, 1):
        random_desc = random.choice(random_descriptions)
        full_message = f"Sample {i}: {random_desc}"
        
        print(f"\n📤 Sending image {i} with random description...")
        print(f"   Description: {random_desc[:50]}...")
        
        success = await send_whatsapp_message(
            to_number,
            full_message,
            image_data["url"]
        )
        
        if success:
            print(f"✅ Image {i} sent successfully!")
        else:
            print(f"❌ Failed to send image {i}")
        
        # Wait between messages
        if i < len(SAMPLE_IMAGES):
            await asyncio.sleep(3)
    
    print("\n✅ Random description test completed!")


async def test_batch_send(recipient_number: str = None):
    """Test sending all images quickly in a batch"""
    
    to_number = recipient_number or TEST_RECIPIENT
    
    print(f"\n⚡ Starting Batch Send Test")
    print(f"📱 Recipient: {to_number}")
    print("-" * 50)
    
    start_time = time.time()
    
    # Send all images with minimal delay
    tasks = []
    for i, image_data in enumerate(SAMPLE_IMAGES, 1):
        message = f"Batch Image {i}: {image_data['description']}"
        # Create tasks but don't await them yet
        task = send_whatsapp_message(to_number, message, image_data["url"])
        tasks.append(task)
        # Small delay to avoid overwhelming the API
        await asyncio.sleep(0.5)
    
    # Wait for all tasks to complete
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    end_time = time.time()
    duration = end_time - start_time
    
    # Check results
    success_count = sum(1 for r in results if r is True)
    
    print(f"\n📊 Batch Send Results:")
    print(f"   Total images: {len(SAMPLE_IMAGES)}")
    print(f"   Successful: {success_count}")
    print(f"   Failed: {len(SAMPLE_IMAGES) - success_count}")
    print(f"   Duration: {duration:.2f} seconds")
    print(f"   Average time per image: {duration/len(SAMPLE_IMAGES):.2f} seconds")


def main():
    """Main function to run tests"""
    import sys
    
    # Check if recipient number provided as argument
    recipient = None
    if len(sys.argv) > 1:
        recipient = sys.argv[1]
        if not recipient.startswith("+"):
            recipient = "+" + recipient
    
    print("🤖 EnableX WhatsApp Image Testing Tool")
    print("=" * 50)
    
    if not recipient:
        print(f"ℹ️  No recipient provided. Using default: {TEST_RECIPIENT}")
        print(f"   To specify a recipient, run: python {sys.argv[0]} +919999999999")
        print()
        response = input("Continue with default number? (y/n): ")
        if response.lower() != 'y':
            print("Exiting...")
            return
    
    # Menu
    print("\nSelect test mode:")
    print("1. Send images with original descriptions")
    print("2. Send images with random descriptions")
    print("3. Batch send test (rapid sending)")
    print("4. Run all tests")
    
    choice = input("\nEnter your choice (1-4): ")
    
    if choice == "1":
        asyncio.run(test_send_images(recipient))
    elif choice == "2":
        asyncio.run(test_random_descriptions(recipient))
    elif choice == "3":
        asyncio.run(test_batch_send(recipient))
    elif choice == "4":
        asyncio.run(test_send_images(recipient))
        print("\n" + "=" * 50 + "\n")
        asyncio.run(test_random_descriptions(recipient))
        print("\n" + "=" * 50 + "\n")
        asyncio.run(test_batch_send(recipient))
    else:
        print("Invalid choice. Exiting...")


if __name__ == "__main__":
    main()