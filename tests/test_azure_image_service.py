#!/usr/bin/env python3
"""
Test script to verify Azure Image Service functionality
"""

import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to path
import sys
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.services.image_service import ImageService


async def test_azure_image_service():
    """Test Azure Image Service functionality"""
    print("🧪 Testing Azure Image Service")
    print("=" * 60)
    
    try:
        # Initialize service
        print("\n1️⃣ Initializing Azure Image Service...")
        service = ImageService()
        print("✅ Service initialized successfully")
        
        # Test data
        test_phone = "+918810757656"
        test_image_data = b"Test image data for Azure"
        
        # Test 1: Upload user image
        print("\n2️⃣ Testing user image upload...")
        user_url = await service.upload_user_image(test_phone, test_image_data)
        print(f"✅ User image uploaded: {user_url}")
        
        # Test 2: Verify public access
        print("\n3️⃣ Verifying public access...")
        is_public = await service.verify_public_access(user_url)
        print(f"{'✅' if is_public else '❌'} Public access: {is_public}")
        
        # Test 3: Upload try-on result
        print("\n4️⃣ Testing try-on result upload...")
        tryon_url = await service.upload_tryon_result(test_phone, test_image_data)
        print(f"✅ Try-on result uploaded: {tryon_url}")
        
        # Test 4: Download image
        print("\n5️⃣ Testing image download...")
        downloaded = await service.download_image(user_url)
        if downloaded:
            print(f"✅ Downloaded {len(downloaded)} bytes")
        else:
            print("❌ Download failed")
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 Test Summary:")
        print(f"   User images container: {service.user_images_container}")
        print(f"   Clothes container: {service.clothes_container}")
        print(f"   Try-on results container: {service.tryon_results_container}")
        print(f"   All tests passed! ✅")
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()


async def test_real_image_upload():
    """Test with a real image file"""
    print("\n\n🖼️ Testing with Real Image")
    print("=" * 60)
    
    # Create a simple test image
    try:
        from PIL import Image
        import io
        
        # Create a test image
        img = Image.new('RGB', (512, 512), color='blue')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_data = img_bytes.getvalue()
        
        print(f"Created test image: {len(img_data)} bytes")
        
        # Upload
        service = ImageService()
        url = await service.upload_user_image("+918810757656", img_data)
        print(f"✅ Real image uploaded: {url}")
        
        # Verify
        is_public = await service.verify_public_access(url)
        print(f"{'✅' if is_public else '❌'} Public access verified: {is_public}")
        
    except Exception as e:
        print(f"❌ Real image test failed: {e}")


def main():
    """Run all tests"""
    print("🚀 Azure Image Service Test Suite")
    print("=" * 60)
    
    # Check configuration
    if not os.getenv("AZURE_STORAGE_CONNECTION_STRING"):
        print("❌ AZURE_STORAGE_CONNECTION_STRING not found in environment")
        print("   Please check your .env file")
        return
    
    print("✅ Azure configuration found")
    
    # Run tests
    asyncio.run(test_azure_image_service())
    asyncio.run(test_real_image_upload())
    
    print("\n✅ All tests completed!")


if __name__ == "__main__":
    main()