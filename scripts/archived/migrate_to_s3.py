#!/usr/bin/env python3
"""
Script to migrate existing local images to S3 and update MongoDB records
"""

import os
import sys
import asyncio
from datetime import datetime
from typing import List, Dict, Any

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from src.models.database import Clothes, init_db
from src.services.image_service import ImageService
from src.services.s3_bucket_manager import S3BucketManager
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def migrate_images_to_s3():
    """Migrate existing local images to S3 and update database records"""
    
    client = None
    try:
        # Initialize MongoDB connection
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        
        print("🔄 Starting Image Migration to S3")
        print("="*60)
        print(f"MongoDB: {mongo_uri}")
        print(f"Database: {db_name}")
        
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        print("✅ Connected to MongoDB")
        
        # Initialize S3 services
        print("\n🔧 Initializing S3 services...")
        bucket_manager = S3BucketManager()
        image_service = ImageService()
        
        # Setup S3 buckets
        print("\n📦 Setting up S3 buckets...")
        bucket_results = await bucket_manager.setup_all_buckets()
        for bucket_type, success in bucket_results.items():
            print(f"   {bucket_type}: {'✅ Ready' if success else '❌ Failed'}")
        
        if not all(bucket_results.values()):
            print("\n❌ Failed to setup all S3 buckets. Aborting migration.")
            return
        
        # Get all clothes from database
        print("\n📊 Fetching existing clothes from database...")
        all_clothes = await Clothes.find_all().to_list()
        print(f"Found {len(all_clothes)} items")
        
        # Get the base path for images
        image_base_path = os.path.join(project_root, "cloths_image")
        
        # Statistics
        migrated_count = 0
        failed_count = 0
        already_migrated = 0
        
        print("\n🚀 Starting migration...")
        print("-"*60)
        
        for idx, clothes in enumerate(all_clothes, 1):
            print(f"\n[{idx}/{len(all_clothes)}] Processing: {clothes.name} (SKU: {clothes.sku})")
            
            # Check if already using S3 URL
            if clothes.main_image_url and (
                clothes.main_image_url.startswith("http://") or 
                clothes.main_image_url.startswith("https://")
            ):
                print("   ⏭️  Already using S3 URL, skipping...")
                already_migrated += 1
                continue
            
            # Extract image filename
            if clothes.main_image_url.startswith("/cloths_image/"):
                image_filename = clothes.main_image_url.replace("/cloths_image/", "")
            else:
                image_filename = os.path.basename(clothes.main_image_url)
            
            # Construct local image path
            local_image_path = os.path.join(image_base_path, image_filename)
            
            if not os.path.exists(local_image_path):
                print(f"   ⚠️  Image file not found: {local_image_path}")
                failed_count += 1
                continue
            
            try:
                # Read image file
                with open(local_image_path, 'rb') as f:
                    image_data = f.read()
                
                print(f"   📤 Uploading to S3...")
                
                # Upload to S3
                s3_url = await image_service.upload_clothes_image(
                    clothes.sku,
                    image_data
                )
                
                print(f"   ✅ Uploaded: {s3_url}")
                
                # Update database record
                clothes.main_image_url = s3_url
                clothes.gallery_urls = [s3_url]  # Update gallery as well
                await clothes.save()
                
                print(f"   ✅ Database updated")
                migrated_count += 1
                
            except Exception as e:
                print(f"   ❌ Migration failed: {e}")
                failed_count += 1
        
        print("\n" + "="*60)
        print("🎉 Migration Complete!")
        print(f"   ✅ Successfully migrated: {migrated_count}")
        print(f"   ⏭️  Already on S3: {already_migrated}")
        print(f"   ❌ Failed: {failed_count}")
        print(f"   📊 Total processed: {len(all_clothes)}")
        
        # Verify by fetching one item
        if migrated_count > 0:
            print("\n🧪 Verifying migration...")
            sample_item = await Clothes.find_one()
            if sample_item:
                print(f"Sample item: {sample_item.name}")
                print(f"Image URL: {sample_item.main_image_url}")
        
    except Exception as e:
        print(f"\n❌ Migration error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        if client:
            client.close()
            print("\n✅ Closed MongoDB connection")


async def verify_s3_access():
    """Verify that S3 buckets are accessible and images can be uploaded"""
    
    try:
        print("🧪 Testing S3 Access")
        print("="*60)
        
        bucket_manager = S3BucketManager()
        
        # Test each bucket
        buckets_to_test = {
            "User Images": bucket_manager.user_images_bucket,
            "Clothes": bucket_manager.clothes_bucket,
            "Try-on Results": bucket_manager.tryon_results_bucket
        }
        
        for bucket_type, bucket_name in buckets_to_test.items():
            print(f"\n📦 Testing {bucket_type} bucket: {bucket_name}")
            
            # Verify access
            if await bucket_manager.verify_bucket_access(bucket_name):
                print(f"   ✅ Bucket accessible")
                
                # Test upload
                test_url = await bucket_manager.test_public_upload(bucket_name)
                if test_url:
                    print(f"   ✅ Public upload successful")
                    print(f"   🔗 Test URL: {test_url}")
                else:
                    print(f"   ❌ Public upload failed")
            else:
                print(f"   ❌ Bucket not accessible")
        
        print("\n✅ S3 access verification complete")
        
    except Exception as e:
        print(f"\n❌ Verification error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Migrate images to S3")
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify S3 access without migrating"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    if args.verify_only:
        asyncio.run(verify_s3_access())
    else:
        # Show warning and get confirmation
        print("⚠️  WARNING: This will migrate all local images to S3")
        print("Make sure you have:")
        print("1. Configured S3 credentials in .env file")
        print("2. Backed up your database")
        print("3. Tested S3 access (run with --verify-only first)")
        
        response = input("\nDo you want to continue? (yes/no): ")
        
        if response.lower() == 'yes':
            asyncio.run(migrate_images_to_s3())
        else:
            print("Migration cancelled.")