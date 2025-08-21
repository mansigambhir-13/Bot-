#!/usr/bin/env python3
"""
Test all image services to verify E2E storage signature fix
"""

import asyncio
import os
import sys
from dotenv import load_dotenv

# Add project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.services.e2e_image_service import E2EImageService
from src.services.image_service import ImageService

# Load environment variables
load_dotenv()

async def test_e2e_image_service():
    """Test E2EImageService"""
    print("\n🔧 Testing E2EImageService")
    print("-" * 60)
    
    service = E2EImageService()
    
    # Test data
    test_data = b"Test image data for E2E service"
    test_key = "test/e2e_service_test.txt"
    
    try:
        # Upload
        print(f"📤 Uploading via E2EImageService...")
        url = await service.upload_image(test_data, test_key)
        print(f"✅ Upload successful: {url}")
        
        # Cleanup
        try:
            async with service.session.client('s3', endpoint_url=service.endpoint_url, config=service.config) as s3:
                await s3.delete_object(Bucket=service.bucket_name, Key=test_key)
                print(f"🧹 Test file cleaned up")
        except:
            pass
            
        return True
        
    except Exception as e:
        print(f"❌ E2EImageService test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_image_service():
    """Test ImageService"""
    print("\n🔧 Testing ImageService")
    print("-" * 60)
    
    service = ImageService()
    
    # Test data
    test_data = b"Test image data for Image service"
    test_key = "test/image_service_test.txt"
    
    try:
        # Upload
        print(f"📤 Uploading via ImageService...")
        url = await service.upload_image(test_data, test_key, bucket_type="user")
        print(f"✅ Upload successful: {url}")
        
        # Generate presigned URL
        print(f"🔗 Testing presigned URL generation...")
        presigned_url = await service.generate_presigned_url(test_key, bucket_type="user")
        print(f"✅ Presigned URL generated: {presigned_url[:50]}...")
        
        # Cleanup
        try:
            bucket_name = service.user_images_bucket
            async with service.session.client('s3', 
                                            endpoint_url=service.endpoint_url if service.endpoint_url else None,
                                            config=service.config) as s3:
                await s3.delete_object(Bucket=bucket_name, Key=test_key)
                print(f"🧹 Test file cleaned up")
        except:
            pass
            
        return True
        
    except Exception as e:
        print(f"❌ ImageService test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run all tests"""
    print("🚀 Testing All Image Services with E2E Signature Fix")
    print("=" * 60)
    
    # Check credentials
    e2e_access = os.getenv("E2E_ACCESS_KEY") or os.getenv("S3_ACCESS_KEY_ID")
    e2e_secret = os.getenv("E2E_SECRET_KEY") or os.getenv("S3_SECRET_ACCESS_KEY")
    e2e_endpoint = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    
    print(f"📋 Configuration:")
    print(f"   Endpoint: {e2e_endpoint}")
    print(f"   Access Key: {'✅ Set' if e2e_access else '❌ Missing'}")
    print(f"   Secret Key: {'✅ Set' if e2e_secret else '❌ Missing'}")
    
    if not all([e2e_access, e2e_secret, e2e_endpoint]):
        print("\n❌ Missing E2E/S3 credentials. Please check your .env file.")
        return
    
    # Run tests
    e2e_success = await test_e2e_image_service()
    image_success = await test_image_service()
    
    # Summary
    print("\n📊 Test Summary:")
    print(f"   E2EImageService: {'✅ Passed' if e2e_success else '❌ Failed'}")
    print(f"   ImageService: {'✅ Passed' if image_success else '❌ Failed'}")
    
    if e2e_success and image_success:
        print("\n🎉 All tests passed! The signature fix is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Please check the error messages above.")
        print("\n💡 Common issues:")
        print("   1. Invalid credentials")
        print("   2. Incorrect endpoint URL")
        print("   3. Bucket doesn't exist or no permissions")
        print("   4. Network connectivity issues")

if __name__ == "__main__":
    asyncio.run(main())