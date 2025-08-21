#!/usr/bin/env python3
"""
Migrate clothing images to a public storage solution
Supports Cloudinary or creating a separate public E2E bucket
"""

import os
import sys
import asyncio
import httpx
from typing import Optional

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from src.models.database import Clothes, init_db
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def check_cloudinary_setup():
    """Check if Cloudinary is configured"""
    
    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
    api_key = os.getenv("CLOUDINARY_API_KEY")
    api_secret = os.getenv("CLOUDINARY_API_SECRET")
    
    if all([cloud_name, api_key, api_secret]):
        print("✅ Cloudinary is configured")
        return True
    else:
        print("❌ Cloudinary is not configured")
        print("\nTo use Cloudinary:")
        print("1. Sign up at https://cloudinary.com (free)")
        print("2. Add to .env:")
        print("   CLOUDINARY_CLOUD_NAME=your_cloud_name")
        print("   CLOUDINARY_API_KEY=your_api_key")
        print("   CLOUDINARY_API_SECRET=your_api_secret")
        return False


async def migrate_to_cloudinary():
    """Migrate clothing images to Cloudinary"""
    
    from src.services.cloudinary_service import CloudinaryService
    
    print("\n☁️ Migrating to Cloudinary")
    print("="*60)
    
    cloudinary_service = CloudinaryService()
    if not cloudinary_service.configured:
        print("❌ Cloudinary not configured. Please set up credentials first.")
        return
    
    client = None
    try:
        # Initialize database
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes
        all_clothes = await Clothes.find_all().to_list()
        print(f"Found {len(all_clothes)} items to migrate")
        
        migrated = 0
        failed = 0
        
        for idx, item in enumerate(all_clothes, 1):
            print(f"\n[{idx}/{len(all_clothes)}] {item.name} (SKU: {item.sku})")
            
            # Skip if already on Cloudinary
            if item.main_image_url and "cloudinary" in item.main_image_url:
                print("   ⏭️  Already on Cloudinary")
                continue
            
            # Download existing image
            if item.main_image_url and item.main_image_url.startswith("http"):
                try:
                    async with httpx.AsyncClient() as http_client:
                        response = await http_client.get(item.main_image_url)
                        if response.status_code == 200:
                            image_data = response.content
                        else:
                            print(f"   ❌ Failed to download: HTTP {response.status_code}")
                            failed += 1
                            continue
                except Exception as e:
                    print(f"   ❌ Download error: {e}")
                    failed += 1
                    continue
            else:
                print("   ❌ No valid URL to migrate")
                failed += 1
                continue
            
            # Upload to Cloudinary
            try:
                new_url = await cloudinary_service.upload_clothes_image(item.sku, image_data)
                if new_url:
                    print(f"   ✅ Uploaded to Cloudinary: {new_url}")
                    
                    # Update MongoDB
                    item.main_image_url = new_url
                    item.gallery_urls = [new_url]
                    await item.save()
                    
                    migrated += 1
                else:
                    print("   ❌ Cloudinary upload failed")
                    failed += 1
                    
            except Exception as e:
                print(f"   ❌ Error: {e}")
                failed += 1
        
        print(f"\n📊 Migration Complete:")
        print(f"   ✅ Migrated: {migrated}")
        print(f"   ❌ Failed: {failed}")
        print(f"   📊 Total: {len(all_clothes)}")
        
    finally:
        if client:
            client.close()


async def setup_public_urls_nginx():
    """Setup instructions for Nginx proxy solution"""
    
    print("\n🌐 Nginx Proxy Setup for E2E Networks")
    print("="*60)
    
    print("\nThis solution creates a public proxy for your E2E images:")
    
    print("\n1. Set up a VPS (DigitalOcean, AWS EC2, etc.)")
    print("\n2. Install Nginx:")
    print("   sudo apt update")
    print("   sudo apt install nginx")
    
    print("\n3. Create configuration file: /etc/nginx/sites-available/e2e-proxy")
    
    nginx_config = """
server {
    listen 80;
    server_name images.yourdomain.com;
    
    # Proxy for clothing images
    location /clothes/ {
        # E2E endpoint
        proxy_pass https://objectstore.e2enetworks.net/osho-data/clothes/;
        
        # Headers
        proxy_set_header Host objectstore.e2enetworks.net;
        proxy_set_header Authorization "AWS YOUR_ACCESS_KEY:SIGNATURE";
        
        # Cache for performance
        proxy_cache_valid 200 7d;
        proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=images:10m;
        
        # CORS
        add_header Access-Control-Allow-Origin *;
        add_header Cache-Control "public, max-age=604800";
    }
    
    # Proxy for try-on results
    location /tryon/ {
        proxy_pass https://objectstore.e2enetworks.net/osho-data/tryon-results/;
        proxy_set_header Host objectstore.e2enetworks.net;
        proxy_set_header Authorization "AWS YOUR_ACCESS_KEY:SIGNATURE";
        
        # Shorter cache for results
        proxy_cache_valid 200 1h;
        
        # CORS
        add_header Access-Control-Allow-Origin *;
    }
}
"""
    
    print(nginx_config)
    
    print("\n4. Enable the site:")
    print("   sudo ln -s /etc/nginx/sites-available/e2e-proxy /etc/nginx/sites-enabled/")
    print("   sudo nginx -t")
    print("   sudo systemctl reload nginx")
    
    print("\n5. Set up SSL with Let's Encrypt:")
    print("   sudo apt install certbot python3-certbot-nginx")
    print("   sudo certbot --nginx -d images.yourdomain.com")
    
    print("\n6. Update MongoDB URLs:")
    print("   From: https://objectstore.e2enetworks.net/osho-data/clothes/TSH001.jpg")
    print("   To: https://images.yourdomain.com/clothes/TSH001.jpg")


async def update_urls_to_proxy(proxy_domain: str):
    """Update MongoDB URLs to use proxy domain"""
    
    print(f"\n🔄 Updating URLs to use proxy: {proxy_domain}")
    print("="*60)
    
    client = None
    try:
        # Initialize database
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes
        all_clothes = await Clothes.find_all().to_list()
        
        updated = 0
        
        for item in all_clothes:
            if item.main_image_url and "objectstore.e2enetworks.net" in item.main_image_url:
                # Replace E2E domain with proxy domain
                old_url = item.main_image_url
                new_url = old_url.replace(
                    "https://objectstore.e2enetworks.net/osho-data",
                    f"https://{proxy_domain}"
                )
                
                print(f"\n{item.name} (SKU: {item.sku})")
                print(f"   Old: {old_url}")
                print(f"   New: {new_url}")
                
                item.main_image_url = new_url
                if item.gallery_urls:
                    item.gallery_urls = [new_url]
                
                await item.save()
                updated += 1
        
        print(f"\n✅ Updated {updated} items")
        
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Migrate clothes to public storage")
    parser.add_argument(
        "action",
        choices=["check", "cloudinary", "nginx", "update-proxy"],
        help="Action to perform"
    )
    parser.add_argument(
        "--proxy-domain",
        help="Proxy domain for update-proxy action (e.g., images.yourdomain.com)"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    if args.action == "check":
        asyncio.run(check_cloudinary_setup())
        print("\n" + "="*60)
        print("📋 Available Options:")
        print("1. Cloudinary (Recommended) - Free, always public")
        print("2. Nginx Proxy - Requires VPS but works with E2E")
        print("3. Contact E2E Support - Ask for public bucket access")
    
    elif args.action == "cloudinary":
        if asyncio.run(check_cloudinary_setup()):
            asyncio.run(migrate_to_cloudinary())
    
    elif args.action == "nginx":
        asyncio.run(setup_public_urls_nginx())
    
    elif args.action == "update-proxy":
        if not args.proxy_domain:
            print("❌ Please provide --proxy-domain")
        else:
            asyncio.run(update_urls_to_proxy(args.proxy_domain))