#!/usr/bin/env python3
"""
Test Twilio media download functionality
"""

import os
import sys
import asyncio
import httpx
from typing import Optional

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def test_twilio_media_download(media_url: str) -> Optional[bytes]:
    """Test downloading media from a Twilio URL"""
    
    print("🔍 Testing Twilio Media Download")
    print("="*60)
    
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    
    if not account_sid or not auth_token:
        print("❌ Twilio credentials not found in .env file")
        return None
    
    print(f"📋 Configuration:")
    print(f"   Account SID: {account_sid[:8]}...{account_sid[-4:]}")
    print(f"   Auth Token: {'*' * 32}")
    print(f"   Media URL: {media_url}")
    print()
    
    try:
        print("📥 Step 1: Testing without redirect following")
        async with httpx.AsyncClient(timeout=30.0) as client:
            response1 = await client.get(
                media_url,
                auth=(account_sid, auth_token),
                follow_redirects=False
            )
            
            print(f"   Status: {response1.status_code}")
            print(f"   Headers: {dict(response1.headers)}")
            
            if response1.status_code == 307:
                redirect_url = response1.headers.get("location")
                print(f"   Redirect to: {redirect_url}")
            
        print("\n📥 Step 2: Testing with redirect following")
        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True
        ) as client:
            response2 = await client.get(
                media_url,
                auth=(account_sid, auth_token)
            )
            
            print(f"   Final Status: {response2.status_code}")
            print(f"   Content Type: {response2.headers.get('content-type')}")
            print(f"   Content Length: {len(response2.content)} bytes")
            
            if response2.status_code == 200:
                content_type = response2.headers.get("content-type", "")
                if content_type.startswith("image/"):
                    print("   ✅ Successfully downloaded image!")
                    
                    # Save to file for inspection
                    filename = f"test_image_{asyncio.get_event_loop().time():.0f}.jpg"
                    with open(filename, 'wb') as f:
                        f.write(response2.content)
                    print(f"   💾 Saved as: {filename}")
                    
                    return response2.content
                else:
                    print(f"   ❌ Not an image: {content_type}")
                    print(f"   Response preview: {response2.text[:200]}...")
            else:
                print(f"   ❌ Download failed: {response2.status_code}")
                print(f"   Response: {response2.text[:200]}...")
        
    except Exception as e:
        print(f"❌ Error during download: {e}")
        return None
    
    return None


async def test_s3_upload():
    """Test uploading to S3 after Twilio download"""
    
    print("\n☁️ Testing S3 Upload")
    print("="*60)
    
    # Create a test image
    from PIL import Image
    import io
    
    img = Image.new('RGB', (300, 200), color='orange')
    draw = Image.Draw(img)
    draw.text((50, 80), "Twilio Test Image", fill='black')
    
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='JPEG')
    test_image_data = img_bytes.getvalue()
    
    print(f"📸 Created test image: {len(test_image_data)} bytes")
    
    try:
        from src.services.image_service import ImageService
        image_service = ImageService()
        
        # Test upload
        test_phone = "+1234567890"
        image_url = await image_service.upload_user_image(test_phone, test_image_data)
        
        print(f"✅ Uploaded to S3: {image_url}")
        
        # Test if accessible
        async with httpx.AsyncClient() as client:
            response = await client.get(image_url)
            if response.status_code == 200:
                print("✅ S3 URL is publicly accessible!")
            else:
                print(f"❌ S3 URL returned: {response.status_code}")
        
    except Exception as e:
        print(f"❌ S3 upload failed: {e}")


def show_debug_tips():
    """Show debugging tips for Twilio media issues"""
    
    print("\n🔧 Debugging Tips")
    print("="*60)
    
    print("Common issues and solutions:")
    print()
    
    print("1. 307 Redirect Error:")
    print("   - Twilio redirects to actual media URL")
    print("   - Solution: Enable follow_redirects=True in httpx")
    print()
    
    print("2. Authentication Issues:")
    print("   - Check TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN")
    print("   - Make sure they match your Twilio console")
    print()
    
    print("3. Media URL Expiry:")
    print("   - Twilio media URLs expire after 24 hours")
    print("   - Test with recent messages only")
    print()
    
    print("4. Content-Type Issues:")
    print("   - Verify downloaded content is actually an image")
    print("   - Check content-type header")
    print()
    
    print("To get a fresh media URL for testing:")
    print("1. Send an image to your WhatsApp bot")
    print("2. Check the webhook logs for MediaUrl")
    print("3. Use that URL in this test script")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Twilio media download")
    parser.add_argument(
        "media_url",
        nargs="?",
        help="Twilio media URL to test (optional)"
    )
    parser.add_argument(
        "--s3-only",
        action="store_true", 
        help="Only test S3 upload"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    if args.s3_only:
        asyncio.run(test_s3_upload())
    elif args.media_url:
        asyncio.run(test_twilio_media_download(args.media_url))
        asyncio.run(test_s3_upload())
    else:
        print("💡 No media URL provided. Testing S3 upload only.")
        print("To test Twilio media download, provide a media URL:")
        print("python scripts/test_twilio_media.py 'https://api.twilio.com/...MediaUrl...'")
        print()
        asyncio.run(test_s3_upload())
        show_debug_tips()