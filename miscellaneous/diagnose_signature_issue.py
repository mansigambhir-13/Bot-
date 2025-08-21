#!/usr/bin/env python3
"""
Diagnose E2E storage signature issues
"""

import os
import sys
import asyncio
import aioboto3
from aiobotocore.config import AioConfig
from dotenv import load_dotenv
import traceback

# Load environment variables
load_dotenv()

async def test_signature_versions():
    """Test different signature versions with E2E storage"""
    
    print("🔍 E2E Storage Signature Diagnosis")
    print("=" * 60)
    
    # Get credentials
    access_key = os.getenv("E2E_ACCESS_KEY") or os.getenv("S3_ACCESS_KEY_ID")
    secret_key = os.getenv("E2E_SECRET_KEY") or os.getenv("S3_SECRET_ACCESS_KEY")
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    bucket_name = os.getenv("E2E_BUCKET_NAME", "cloths-data")
    region = os.getenv("S3_REGION", "us-east-1")
    
    print(f"📋 Configuration:")
    print(f"   Endpoint: {endpoint_url}")
    print(f"   Bucket: {bucket_name}")
    print(f"   Region: {region}")
    print(f"   Access Key: {'✅ Set' if access_key else '❌ Missing'}")
    print(f"   Secret Key: {'✅ Set' if secret_key else '❌ Missing'}")
    
    if not all([access_key, secret_key, endpoint_url]):
        print("\n❌ Missing credentials!")
        return
    
    # Test data
    test_data = b"Signature test data"
    test_key = "test/signature_test.txt"
    
    # Create session
    session = aioboto3.Session(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region
    )
    
    # Test different configurations
    configs = [
        ("Default (no config)", None),
        ("S3v4 with path addressing", AioConfig(
            signature_version='s3v4',
            s3={'addressing_style': 'path'}
        )),
        ("S3v4 with virtual addressing", AioConfig(
            signature_version='s3v4',
            s3={'addressing_style': 'virtual'}
        )),
        ("S3v4 only", AioConfig(signature_version='s3v4')),
        ("S3 (v2) signature", AioConfig(signature_version='s3')),
    ]
    
    print(f"\n🧪 Testing different signature configurations:")
    
    for config_name, config in configs:
        print(f"\n📝 Testing: {config_name}")
        try:
            # Try upload
            async with session.client('s3', endpoint_url=endpoint_url, config=config) as s3:
                await s3.put_object(
                    Bucket=bucket_name,
                    Key=test_key,
                    Body=test_data,
                    ContentType='text/plain'
                )
                print(f"   ✅ Upload successful!")
                
                # Try to delete
                await s3.delete_object(Bucket=bucket_name, Key=test_key)
                print(f"   ✅ Delete successful!")
                
                # This config works!
                print(f"   🎉 This configuration works!")
                
        except Exception as e:
            error_msg = str(e)
            if "SignatureDoesNotMatch" in error_msg:
                print(f"   ❌ Signature mismatch error")
            elif "NoSuchBucket" in error_msg:
                print(f"   ❌ Bucket '{bucket_name}' not found")
            else:
                print(f"   ❌ Error: {error_msg}")
            
            # Print more details for signature errors
            if "SignatureDoesNotMatch" in error_msg:
                print(f"   📋 Full error:")
                print(f"      {error_msg}")
    
    print("\n💡 Recommendations:")
    print("   1. If 'S3v4 with path addressing' works, use that configuration")
    print("   2. Make sure your E2E endpoint URL is correct (e.g., https://objectstore.e2enetworks.net)")
    print("   3. Verify your access key and secret key are valid")
    print("   4. Check if the bucket exists and you have permissions")

if __name__ == "__main__":
    asyncio.run(test_signature_versions())