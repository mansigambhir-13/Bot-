"""
Test script for EnableX image download functionality
Tests the token generation and get-media API
"""

import asyncio
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from src.webhook.enablex_token_manager import get_token_manager
from src.webhook.enablex_webhook import download_media

# Load environment variables
load_dotenv()


async def test_token_generation():
    """Test token generation"""
    print("\n=== Testing Token Generation ===")
    
    try:
        token_manager = get_token_manager()
        token = await token_manager.get_token()
        
        print(f"✅ Token generated successfully")
        print(f"   Token (first 20 chars): {token[:20]}...")
        
        # Test getting token again (should use cached)
        token2 = await token_manager.get_token()
        print(f"✅ Second token request (should be cached): {'Same' if token == token2 else 'Different'}")
        
        return True
        
    except Exception as e:
        print(f"❌ Token generation failed: {e}")
        return False


async def test_image_download(file_link: str):
    """Test image download with a fileLink"""
    print(f"\n=== Testing Image Download ===")
    print(f"FileLink: {file_link}")
    
    try:
        image_data = await download_media(file_link)
        
        if image_data:
            print(f"✅ Image downloaded successfully")
            print(f"   Size: {len(image_data)} bytes")
            
            # Save to file for verification
            with open("test_downloaded_image.jpg", "wb") as f:
                f.write(image_data)
            print(f"   Saved to: test_downloaded_image.jpg")
            
            return True
        else:
            print(f"❌ Image download failed - no data returned")
            return False
            
    except Exception as e:
        print(f"❌ Image download error: {e}")
        return False


async def main():
    """Run all tests"""
    print("Starting EnableX Image Download Tests")
    print("=====================================")
    
    # Test 1: Token generation
    token_success = await test_token_generation()
    
    # Test 2: Image download (if you have a test fileLink)
    test_file_link = os.getenv("TEST_ENABLEX_FILE_LINK")
    
    if test_file_link:
        download_success = await test_image_download(test_file_link)
    else:
        print("\n⚠️  No TEST_ENABLEX_FILE_LINK environment variable set")
        print("   To test image download, set TEST_ENABLEX_FILE_LINK to a valid EnableX fileLink")
        print("   Example: export TEST_ENABLEX_FILE_LINK='https://rcmmedia.instaalerts.zone/...'")
        download_success = None
    
    # Summary
    print("\n=== Test Summary ===")
    print(f"Token Generation: {'✅ PASS' if token_success else '❌ FAIL'}")
    if download_success is not None:
        print(f"Image Download: {'✅ PASS' if download_success else '❌ FAIL'}")
    else:
        print(f"Image Download: ⏭️  SKIPPED (no test fileLink)")
    
    print("\nTo fully test image download:")
    print("1. Send an image to your EnableX WhatsApp number")
    print("2. Check the webhook logs for the fileLink")
    print("3. Set TEST_ENABLEX_FILE_LINK environment variable")
    print("4. Run this test again")


if __name__ == "__main__":
    asyncio.run(main())