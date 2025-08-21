#!/usr/bin/env python3
"""
Test script to verify S3 public access configuration
"""

import os
import sys
import asyncio
import httpx
from datetime import datetime

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.services.image_service import ImageService
from src.services.s3_bucket_manager import S3BucketManager
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def test_s3_public_access():
    """Test S3 public access configuration"""
    
    print("🧪 S3 Public Access Test")
    print("="*60)
    
    # Initialize services
    bucket_manager = S3BucketManager()
    image_service = ImageService()
    
    # Test data
    test_phone = "+1234567890"
    test_sku = "TEST001"
    test_image_data = b"Test image content for S3 public access verification"
    
    results = {
        "bucket_setup": False,
        "user_image_upload": False,
        "clothes_image_upload": False,
        "tryon_result_upload": False,
        "public_access_user": False,
        "public_access_clothes": False,
        "public_access_tryon": False
    }
    
    try:
        # Step 1: Setup buckets
        print("\n📦 Step 1: Setting up S3 buckets...")
        bucket_results = await bucket_manager.setup_all_buckets()
        results["bucket_setup"] = all(bucket_results.values())
        
        for bucket_type, success in bucket_results.items():
            print(f"   {bucket_type}: {'✅ Success' if success else '❌ Failed'}")
        
        if not results["bucket_setup"]:
            print("\n❌ Failed to setup buckets. Aborting tests.")
            return results
        
        # Step 2: Test user image upload
        print("\n📤 Step 2: Testing user image upload...")
        try:
            user_image_url = await image_service.upload_user_image(test_phone, test_image_data)
            results["user_image_upload"] = True
            print(f"   ✅ Uploaded: {user_image_url}")
            
            # Test public access
            async with httpx.AsyncClient() as client:
                response = await client.get(user_image_url)
                results["public_access_user"] = response.status_code == 200
                print(f"   Public access: {'✅ Success' if results['public_access_user'] else '❌ Failed'}")
                if not results["public_access_user"]:
                    print(f"   Status code: {response.status_code}")
                    print(f"   Response: {response.text[:200]}...")
        except Exception as e:
            print(f"   ❌ Failed: {e}")
        
        # Step 3: Test clothes image upload
        print("\n📤 Step 3: Testing clothes image upload...")
        try:
            clothes_image_url = await image_service.upload_clothes_image(test_sku, test_image_data)
            results["clothes_image_upload"] = True
            print(f"   ✅ Uploaded: {clothes_image_url}")
            
            # Test public access
            async with httpx.AsyncClient() as client:
                response = await client.get(clothes_image_url)
                results["public_access_clothes"] = response.status_code == 200
                print(f"   Public access: {'✅ Success' if results['public_access_clothes'] else '❌ Failed'}")
                if not results["public_access_clothes"]:
                    print(f"   Status code: {response.status_code}")
                    print(f"   Response: {response.text[:200]}...")
        except Exception as e:
            print(f"   ❌ Failed: {e}")
        
        # Step 4: Test try-on result upload
        print("\n📤 Step 4: Testing try-on result upload...")
        try:
            tryon_image_url = await image_service.upload_tryon_result(test_phone, test_image_data)
            results["tryon_result_upload"] = True
            print(f"   ✅ Uploaded: {tryon_image_url}")
            
            # Test public access
            async with httpx.AsyncClient() as client:
                response = await client.get(tryon_image_url)
                results["public_access_tryon"] = response.status_code == 200
                print(f"   Public access: {'✅ Success' if results['public_access_tryon'] else '❌ Failed'}")
                if not results["public_access_tryon"]:
                    print(f"   Status code: {response.status_code}")
                    print(f"   Response: {response.text[:200]}...")
        except Exception as e:
            print(f"   ❌ Failed: {e}")
        
        # Summary
        print("\n" + "="*60)
        print("📊 Test Summary:")
        
        all_passed = True
        for test_name, passed in results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"   {test_name}: {status}")
            if not passed:
                all_passed = False
        
        print("\n" + "="*60)
        if all_passed:
            print("🎉 All tests passed! S3 public access is properly configured.")
        else:
            print("⚠️  Some tests failed. Please check your S3 configuration.")
            print("\nTroubleshooting tips:")
            print("1. Ensure S3 credentials are correctly set in .env")
            print("2. Check if buckets have proper ACL permissions")
            print("3. Verify endpoint URL is correct")
            print("4. For E2E Networks, ensure bucket policies allow public access")
        
    except Exception as e:
        print(f"\n❌ Test error: {e}")
        import traceback
        traceback.print_exc()
    
    return results


async def test_whatsapp_compatibility():
    """Test if uploaded images work with WhatsApp"""
    
    print("\n📱 WhatsApp Compatibility Test")
    print("="*60)
    
    image_service = ImageService()
    
    try:
        # Create a simple test image
        from PIL import Image
        import io
        
        # Create a simple image
        img = Image.new('RGB', (100, 100), color='red')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_data = img_bytes.getvalue()
        
        # Upload to S3
        print("\n📤 Uploading test image...")
        test_url = await image_service.upload_user_image("+test", img_data)
        print(f"✅ Uploaded to: {test_url}")
        
        print("\n📋 Instructions to test WhatsApp compatibility:")
        print("1. Send a test message to your WhatsApp bot")
        print("2. The bot should respond with this test image URL")
        print(f"3. Test URL: {test_url}")
        print("4. If the image displays in WhatsApp, public access is working!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test S3 public access")
    parser.add_argument(
        "--whatsapp",
        action="store_true",
        help="Run WhatsApp compatibility test"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    if args.whatsapp:
        asyncio.run(test_whatsapp_compatibility())
    else:
        asyncio.run(test_s3_public_access())