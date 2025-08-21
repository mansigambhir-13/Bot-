#!/usr/bin/env python3
"""
Script to update MongoDB image URLs with S3 public URLs
Can be used to fix URLs or update to new S3 endpoints
"""

import os
import sys
import asyncio
from typing import Dict, List, Optional
import re

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from src.models.database import Clothes, init_db
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def check_current_urls():
    """Check and categorize current URLs in MongoDB"""
    
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print("🔍 Checking Current URLs in MongoDB")
    print("="*60)
    
    client = None
    try:
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes
        all_clothes = await Clothes.find_all().to_list()
        print(f"Found {len(all_clothes)} items in database\n")
        
        # Categorize URLs
        categories = {
            "s3_urls": [],
            "local_paths": [],
            "http_urls": [],
            "missing_urls": [],
            "other": []
        }
        
        for item in all_clothes:
            url = item.main_image_url
            
            if not url:
                categories["missing_urls"].append(item)
            elif url.startswith("https://") or url.startswith("http://"):
                if any(s3_indicator in url for s3_indicator in ["s3", "amazonaws", "objectstore", os.getenv("S3_ENDPOINT_URL", "")]):
                    categories["s3_urls"].append(item)
                else:
                    categories["http_urls"].append(item)
            elif url.startswith("/"):
                categories["local_paths"].append(item)
            else:
                categories["other"].append(item)
        
        # Display results
        print("📊 URL Categories:")
        print(f"   S3 URLs: {len(categories['s3_urls'])}")
        print(f"   Local paths: {len(categories['local_paths'])}")
        print(f"   Other HTTP URLs: {len(categories['http_urls'])}")
        print(f"   Missing URLs: {len(categories['missing_urls'])}")
        print(f"   Other: {len(categories['other'])}")
        
        # Show samples
        if categories["local_paths"]:
            print(f"\n📁 Sample local paths (need S3 migration):")
            for item in categories["local_paths"][:5]:
                print(f"   - {item.name}: {item.main_image_url}")
        
        if categories["s3_urls"]:
            print(f"\n☁️  Sample S3 URLs (already migrated):")
            for item in categories["s3_urls"][:5]:
                print(f"   - {item.name}: {item.main_image_url}")
        
        return categories
        
    finally:
        if client:
            client.close()


async def update_url_pattern(old_pattern: str, new_pattern: str, dry_run: bool = True):
    """Update URLs matching a pattern with a new pattern"""
    
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print(f"\n🔄 URL Pattern Update")
    print("="*60)
    print(f"Old pattern: {old_pattern}")
    print(f"New pattern: {new_pattern}")
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE UPDATE'}")
    print()
    
    client = None
    try:
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes
        all_clothes = await Clothes.find_all().to_list()
        
        updated_count = 0
        
        for item in all_clothes:
            if item.main_image_url and old_pattern in item.main_image_url:
                old_url = item.main_image_url
                new_url = item.main_image_url.replace(old_pattern, new_pattern)
                
                print(f"\n📝 {item.name} (SKU: {item.sku})")
                print(f"   Old: {old_url}")
                print(f"   New: {new_url}")
                
                if not dry_run:
                    item.main_image_url = new_url
                    # Also update gallery URLs
                    if item.gallery_urls:
                        item.gallery_urls = [url.replace(old_pattern, new_pattern) for url in item.gallery_urls]
                    await item.save()
                    print("   ✅ Updated")
                else:
                    print("   🔍 Would update (dry run)")
                
                updated_count += 1
        
        print(f"\n{'Would update' if dry_run else 'Updated'} {updated_count} items")
        
        if dry_run and updated_count > 0:
            print("\n💡 To apply these changes, run with --execute flag")
        
    finally:
        if client:
            client.close()


async def fix_s3_urls(endpoint_url: Optional[str] = None):
    """Fix S3 URLs to use proper endpoint and bucket configuration"""
    
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    # Get S3 configuration
    s3_endpoint = endpoint_url or os.getenv("S3_ENDPOINT_URL", "")
    clothes_bucket = os.getenv("S3_CLOTHES_BUCKET", "clothes")
    
    print(f"\n🔧 Fixing S3 URLs")
    print("="*60)
    print(f"S3 Endpoint: {s3_endpoint}")
    print(f"Clothes Bucket: {clothes_bucket}")
    print()
    
    if not s3_endpoint:
        print("❌ S3_ENDPOINT_URL not set. Please configure it in .env")
        return
    
    client = None
    try:
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes
        all_clothes = await Clothes.find_all().to_list()
        
        fixed_count = 0
        
        for item in all_clothes:
            if item.main_image_url:
                updated = False
                new_url = item.main_image_url
                
                # Fix common patterns
                # Pattern 1: /cloths_image/filename.jpg -> S3 URL
                if item.main_image_url.startswith("/cloths_image/"):
                    filename = item.main_image_url.replace("/cloths_image/", "")
                    new_url = f"{s3_endpoint}/{clothes_bucket}/clothes/{item.sku}.jpg"
                    updated = True
                
                # Pattern 2: Wrong bucket name
                elif "osho-data" in item.main_image_url and clothes_bucket != "osho-data":
                    new_url = item.main_image_url.replace("osho-data", clothes_bucket)
                    updated = True
                
                # Pattern 3: Missing /clothes/ prefix in key
                elif f"{clothes_bucket}/" in item.main_image_url and "/clothes/" not in item.main_image_url:
                    parts = item.main_image_url.split(f"{clothes_bucket}/")
                    if len(parts) == 2:
                        new_url = f"{parts[0]}{clothes_bucket}/clothes/{parts[1]}"
                        updated = True
                
                if updated:
                    print(f"\n📝 {item.name} (SKU: {item.sku})")
                    print(f"   Old: {item.main_image_url}")
                    print(f"   New: {new_url}")
                    
                    item.main_image_url = new_url
                    # Also update gallery URLs
                    if item.gallery_urls:
                        item.gallery_urls = [new_url]
                    
                    await item.save()
                    print("   ✅ Fixed")
                    fixed_count += 1
        
        print(f"\n✅ Fixed {fixed_count} URLs")
        
    finally:
        if client:
            client.close()


async def verify_urls():
    """Verify that all URLs in MongoDB are accessible"""
    
    import httpx
    
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print(f"\n🧪 Verifying URL Accessibility")
    print("="*60)
    
    client = None
    try:
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes
        all_clothes = await Clothes.find_all().to_list()
        
        accessible = 0
        not_accessible = 0
        
        print(f"Testing {len(all_clothes)} URLs...\n")
        
        async with httpx.AsyncClient(timeout=10.0) as http_client:
            for idx, item in enumerate(all_clothes):
                if item.main_image_url and item.main_image_url.startswith("http"):
                    try:
                        response = await http_client.head(item.main_image_url)
                        if response.status_code == 200:
                            accessible += 1
                            status = "✅"
                        else:
                            not_accessible += 1
                            status = f"❌ ({response.status_code})"
                            print(f"{status} {item.name}: {item.main_image_url}")
                    except Exception as e:
                        not_accessible += 1
                        status = f"❌ (Error: {str(e)[:50]})"
                        print(f"{status} {item.name}: {item.main_image_url}")
                else:
                    not_accessible += 1
                    if item.main_image_url:
                        print(f"❌ (Not HTTP) {item.name}: {item.main_image_url}")
                    else:
                        print(f"❌ (No URL) {item.name}")
                
                # Progress indicator
                if (idx + 1) % 10 == 0:
                    print(f"Progress: {idx + 1}/{len(all_clothes)}")
        
        print(f"\n📊 Results:")
        print(f"   ✅ Accessible: {accessible}")
        print(f"   ❌ Not accessible: {not_accessible}")
        print(f"   📊 Total: {len(all_clothes)}")
        
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Update MongoDB image URLs")
    parser.add_argument(
        "action",
        choices=["check", "update", "fix", "verify"],
        help="Action to perform"
    )
    parser.add_argument(
        "--old-pattern",
        help="Old URL pattern to replace (for 'update' action)"
    )
    parser.add_argument(
        "--new-pattern",
        help="New URL pattern (for 'update' action)"
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute updates (default is dry run)"
    )
    parser.add_argument(
        "--endpoint",
        help="S3 endpoint URL (for 'fix' action)"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    if args.action == "check":
        asyncio.run(check_current_urls())
    
    elif args.action == "update":
        if not args.old_pattern or not args.new_pattern:
            print("❌ Both --old-pattern and --new-pattern are required for update action")
            sys.exit(1)
        asyncio.run(update_url_pattern(
            args.old_pattern,
            args.new_pattern,
            dry_run=not args.execute
        ))
    
    elif args.action == "fix":
        asyncio.run(fix_s3_urls(args.endpoint))
    
    elif args.action == "verify":
        asyncio.run(verify_urls())