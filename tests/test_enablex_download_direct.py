"""
Direct test for EnableX image download with a specific fileLink
"""

import asyncio
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
from src.webhook.enablex_webhook import download_media

# Load environment variables
load_dotenv()


async def test_specific_image():
    """Test image download with a specific fileLink"""
    # The fileLink from your error log
    file_link = "https://rcmmedia.instaalerts.zone/services/media/download?filedata=MtRSBzZc%2Bh1HcIBdxz4fIbO%2B4SDjwrobRBbX5rzA%2Fr%2BOOOkQeT9nB%2B2amNRYuYIo"
    
    print(f"\n=== Testing Image Download ===")
    print(f"FileLink: {file_link[:80]}...")
    
    try:
        image_data = await download_media(file_link)
        
        if image_data:
            print(f"✅ Image downloaded successfully")
            print(f"   Size: {len(image_data)} bytes")
            print(f"   First 10 bytes: {image_data[:10]}")
            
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
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run the test"""
    print("Testing EnableX Image Download with Basic Auth")
    print("=" * 50)
    
    # Check if credentials are set
    app_id = os.getenv("ENABLEX_APP_ID")
    app_key = os.getenv("ENABLEX_APP_KEY")
    
    print(f"App ID configured: {'Yes' if app_id else 'No'}")
    print(f"App Key configured: {'Yes' if app_key else 'No'}")
    
    if not app_id or not app_key:
        print("\n❌ ERROR: ENABLEX_APP_ID and ENABLEX_APP_KEY must be set in .env file")
        return
    
    # Test the download
    success = await test_specific_image()
    
    print(f"\n=== Result: {'✅ SUCCESS' if success else '❌ FAILED'} ===")


if __name__ == "__main__":
    asyncio.run(main())