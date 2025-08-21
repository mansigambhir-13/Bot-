#!/usr/bin/env python3
"""
Quick setup script to initialize S3 buckets with proper public access configuration
"""

import os
import sys
import asyncio

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.services.s3_bucket_manager import S3BucketManager
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def setup_s3_buckets():
    """Setup all S3 buckets with public access configuration"""
    
    print("🚀 S3 Bucket Setup Script")
    print("="*60)
    
    # Check environment variables
    required_vars = [
        "S3_ACCESS_KEY_ID",
        "S3_SECRET_ACCESS_KEY",
        "S3_ENDPOINT_URL",
        "S3_REGION"
    ]
    
    print("📋 Checking environment variables...")
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            missing_vars.append(var)
            print(f"   ❌ {var}: NOT SET")
        else:
            # Mask sensitive values
            if "KEY" in var or "SECRET" in var:
                masked_value = value[:4] + "****" + value[-4:] if len(value) > 8 else "****"
                print(f"   ✅ {var}: {masked_value}")
            else:
                print(f"   ✅ {var}: {value}")
    
    if missing_vars:
        print(f"\n❌ Missing environment variables: {', '.join(missing_vars)}")
        print("Please set these in your .env file and try again.")
        return
    
    # Display bucket configuration
    print("\n📦 Bucket Configuration:")
    print(f"   User Images: {os.getenv('S3_USER_IMAGES_BUCKET', 'user-tryon-images')}")
    print(f"   Clothes: {os.getenv('S3_CLOTHES_BUCKET', 'clothes')}")
    print(f"   Try-on Results: {os.getenv('S3_TRYON_RESULTS_BUCKET', 'tryon-results')}")
    
    # Initialize bucket manager
    print("\n🔧 Initializing S3 Bucket Manager...")
    bucket_manager = S3BucketManager()
    
    # Setup all buckets
    print("\n🏗️  Creating and configuring buckets...")
    print("-"*60)
    
    results = await bucket_manager.setup_all_buckets()
    
    # Display results
    print("\n📊 Setup Results:")
    all_success = True
    for bucket_type, success in results.items():
        status = "✅ Success" if success else "❌ Failed"
        print(f"   {bucket_type}: {status}")
        if not success:
            all_success = False
    
    # Test public access
    if all_success:
        print("\n🧪 Testing public access...")
        test_results = {}
        
        for bucket_type, bucket_name in [
            ("user_images", bucket_manager.user_images_bucket),
            ("clothes", bucket_manager.clothes_bucket),
            ("tryon_results", bucket_manager.tryon_results_bucket)
        ]:
            test_url = await bucket_manager.test_public_upload(bucket_name)
            test_results[bucket_type] = test_url is not None
            
            if test_url:
                print(f"   ✅ {bucket_type}: Public access working")
                print(f"      Test URL: {test_url}")
            else:
                print(f"   ❌ {bucket_type}: Public access test failed")
    
    print("\n" + "="*60)
    if all_success:
        print("🎉 S3 bucket setup completed successfully!")
        print("\n📝 Next steps:")
        print("1. Run the population script to upload clothes images")
        print("2. Test the WhatsApp bot with image uploads")
        print("3. Verify images display correctly in WhatsApp")
    else:
        print("⚠️  Some buckets failed to setup properly.")
        print("\n🔍 Troubleshooting:")
        print("1. Check your S3 credentials are correct")
        print("2. Ensure the S3 endpoint URL is accessible")
        print("3. Verify you have permissions to create buckets")
        print("4. Check the logs for specific error messages")


if __name__ == "__main__":
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    # Display warning for E2E Networks users
    if "e2enetworks" in os.getenv("S3_ENDPOINT_URL", "").lower():
        print("📌 Note for E2E Networks Object Storage users:")
        print("   - Buckets might need to be created via the E2E console first")
        print("   - ACL settings might need to be configured in the console")
        print("   - Contact E2E support if public access issues persist")
        print()
    
    asyncio.run(setup_s3_buckets())