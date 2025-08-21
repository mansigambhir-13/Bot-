#!/usr/bin/env python3
"""
Migrate clothing images from osho-data to the new public cloths-data bucket
"""

import os
import sys
import asyncio
import aioboto3
from typing import Optional
import httpx

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from src.models.database import Clothes, init_db
from dotenv import load_dotenv
import structlog

# Load environment variables
load_dotenv()

logger = structlog.get_logger()


async def copy_to_public_bucket():
    """Copy clothing images from osho-data to cloths-data bucket"""
    
    print("🚀 Migrating Clothing Images to Public Bucket")
    print("="*60)
    
    # E2E credentials
    access_key = os.getenv("E2E_ACCESS_KEY") or os.getenv("S3_ACCESS_KEY_ID")
    secret_key = os.getenv("E2E_SECRET_KEY") or os.getenv("S3_SECRET_ACCESS_KEY")
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    
    old_bucket = "osho-data"
    new_bucket = "cloths-data"
    
    print(f"📦 Source bucket: {old_bucket}")
    print(f"📦 Destination bucket: {new_bucket} (public)")
    print()
    
    if not all([access_key, secret_key, endpoint_url]):
        print("❌ Missing E2E credentials")
        return
    
    # Create session
    session = aioboto3.Session(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name='us-east-1'
    )
    
    copied_count = 0
    failed_count = 0
    
    async with session.client('s3', endpoint_url=endpoint_url) as s3:
        # Test new bucket access
        try:
            await s3.head_bucket(Bucket=new_bucket)
            print(f"✅ Destination bucket '{new_bucket}' is accessible\n")
        except Exception as e:
            print(f"❌ Cannot access destination bucket '{new_bucket}': {e}")
            return
        
        # List objects in old bucket
        try:
            paginator = s3.get_paginator('list_objects_v2')
            
            # Look for clothing images
            prefixes = ['clothes/', 'clothing/']
            
            for prefix in prefixes:
                print(f"\n📂 Checking prefix: {prefix}")
                
                async for page in paginator.paginate(Bucket=old_bucket, Prefix=prefix):
                    if 'Contents' not in page:
                        continue
                    
                    for obj in page['Contents']:
                        old_key = obj['Key']
                        
                        # Skip if not an image
                        if not old_key.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                            continue
                        
                        # New key in public bucket
                        new_key = old_key
                        if not new_key.startswith('clothes/'):
                            # Ensure all images are in clothes/ folder
                            new_key = f"clothes/{old_key.split('/')[-1]}"
                        
                        print(f"\n📋 {old_key}")
                        
                        try:
                            # Copy object to new bucket
                            copy_source = {'Bucket': old_bucket, 'Key': old_key}
                            await s3.copy_object(
                                CopySource=copy_source,
                                Bucket=new_bucket,
                                Key=new_key,
                                ACL='public-read'  # Ensure public access
                            )
                            
                            print(f"   ✅ Copied to: {new_key}")
                            copied_count += 1
                            
                        except Exception as e:
                            print(f"   ❌ Copy failed: {e}")
                            failed_count += 1
        
        except Exception as e:
            print(f"\n❌ Error listing objects: {e}")
    
    print(f"\n📊 Copy Summary:")
    print(f"   ✅ Copied: {copied_count}")
    print(f"   ❌ Failed: {failed_count}")
    
    return copied_count > 0


async def update_mongodb_urls():
    """Update MongoDB to use the new public bucket URLs"""
    
    print("\n🔄 Updating MongoDB URLs")
    print("="*60)
    
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    old_bucket = "osho-data"
    new_bucket = "cloths-data"
    
    client = None
    try:
        # Initialize database
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes
        all_clothes = await Clothes.find_all().to_list()
        print(f"Found {len(all_clothes)} items in database")
        
        updated_count = 0
        already_updated = 0
        
        for item in all_clothes:
            if item.main_image_url:
                # Check if already using new bucket
                if new_bucket in item.main_image_url:
                    already_updated += 1
                    continue
                
                # Update URL to use new bucket
                if old_bucket in item.main_image_url:
                    old_url = item.main_image_url
                    new_url = old_url.replace(f"/{old_bucket}/", f"/{new_bucket}/")
                    
                    # Ensure clothes/ prefix
                    if "/clothes/" not in new_url and "/clothing/" in new_url:
                        new_url = new_url.replace("/clothing/", "/clothes/")
                    
                    print(f"\n📝 {item.name} (SKU: {item.sku})")
                    print(f"   Old: {old_url}")
                    print(f"   New: {new_url}")
                    
                    item.main_image_url = new_url
                    if item.gallery_urls:
                        item.gallery_urls = [new_url]
                    
                    await item.save()
                    updated_count += 1
        
        print(f"\n📊 Update Summary:")
        print(f"   ✅ Updated: {updated_count}")
        print(f"   ⏭️  Already on new bucket: {already_updated}")
        print(f"   📊 Total: {len(all_clothes)}")
        
    finally:
        if client:
            client.close()


async def verify_public_access():
    """Verify that images in the new bucket are publicly accessible"""
    
    print("\n🧪 Verifying Public Access")
    print("="*60)
    
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    new_bucket = "cloths-data"
    
    # Test URLs
    test_urls = [
        f"{endpoint_url}/{new_bucket}/clothes/TSH001.jpg",
        f"{endpoint_url}/{new_bucket}/clothes/SHT002.jpg",
        f"{endpoint_url}/{new_bucket}/clothes/DRS003.jpg",
    ]
    
    print("Testing sample URLs...")
    accessible_count = 0
    
    async with httpx.AsyncClient() as client:
        for url in test_urls:
            try:
                response = await client.head(url, timeout=5.0)
                if response.status_code == 200:
                    print(f"✅ {url} - Publicly accessible")
                    accessible_count += 1
                elif response.status_code == 404:
                    print(f"❓ {url} - Not found (might not be migrated yet)")
                else:
                    print(f"❌ {url} - HTTP {response.status_code}")
            except Exception as e:
                print(f"❌ {url} - Error: {e}")
    
    if accessible_count > 0:
        print(f"\n✅ Public access is working! ({accessible_count} URLs tested successfully)")
    else:
        print("\n⚠️  No URLs were accessible. Please check:")
        print("1. The bucket has public download access enabled")
        print("2. Images have been copied to the new bucket")
        print("3. The endpoint URL is correct")


async def test_new_upload():
    """Test uploading a new image to the public bucket"""
    
    print("\n🧪 Testing New Upload to Public Bucket")
    print("="*60)
    
    # Update ImageService to use new bucket
    from src.services.image_service import ImageService
    
    # Temporarily set the clothes bucket to cloths-data
    os.environ["S3_CLOTHES_BUCKET"] = "cloths-data"
    
    image_service = ImageService()
    
    # Create a test image
    from PIL import Image
    import io
    
    img = Image.new('RGB', (200, 200), color='green')
    draw = Image.Draw(img)
    draw.text((50, 90), "Public Test", fill='white')
    
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='JPEG')
    test_data = img_bytes.getvalue()
    
    try:
        # Upload test image
        test_url = await image_service.upload_clothes_image("TEST_PUBLIC", test_data)
        print(f"✅ Uploaded test image: {test_url}")
        
        # Verify it's accessible
        async with httpx.AsyncClient() as client:
            response = await client.get(test_url)
            if response.status_code == 200:
                print("✅ Test image is publicly accessible!")
            else:
                print(f"❌ Test image returned HTTP {response.status_code}")
                
    except Exception as e:
        print(f"❌ Upload test failed: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Migrate to public cloths-data bucket")
    parser.add_argument(
        "--skip-copy",
        action="store_true",
        help="Skip copying files (only update URLs)"
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify public access"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    print("📌 E2E Networks Public Bucket Migration")
    print("This will migrate clothing images to the public 'cloths-data' bucket")
    print()
    
    if args.verify_only:
        asyncio.run(verify_public_access())
        asyncio.run(test_new_upload())
    else:
        # Step 1: Copy images (unless skipped)
        if not args.skip_copy:
            success = asyncio.run(copy_to_public_bucket())
            if not success:
                print("\n❌ No images were copied. Aborting URL update.")
                sys.exit(1)
        
        # Step 2: Update MongoDB URLs
        asyncio.run(update_mongodb_urls())
        
        # Step 3: Verify access
        asyncio.run(verify_public_access())
        
        print("\n✅ Migration complete!")
        print("\n💡 Next steps:")
        print("1. Update your .env file:")
        print("   S3_CLOTHES_BUCKET=cloths-data")
        print("2. Test the WhatsApp bot with clothing queries")
        print("3. Verify images display properly in WhatsApp")