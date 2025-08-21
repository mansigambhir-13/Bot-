#!/usr/bin/env python3
"""
Migrate clothing images from MongoDB to Azure Blob Storage
Downloads images from current URLs, uploads to Azure, and updates MongoDB
"""

import os
import sys
import asyncio
import httpx
import json
from datetime import datetime
from typing import Optional, Dict, List, Tuple
import traceback
from urllib.parse import urlparse
import base64

# Add project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from azure.storage.blob import BlobServiceClient, ContentSettings
from src.models.database import Clothes, init_db
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class MongoDBToAzureMigrator:
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.blob_service_client = None
        self.container_name = "clothing-images"
        self.mongo_client = None
        self.stats = {
            "total": 0,
            "skipped": 0,
            "migrated": 0,
            "failed": 0,
            "already_azure": 0
        }
        self.failed_items = []
        
    async def setup_azure(self):
        """Setup Azure Blob Storage connection"""
        connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        
        if not connection_string:
            print("\n🔧 Azure Storage Setup Required")
            print("-" * 50)
            print("You need an Azure Storage connection string.")
            print("You can find this in Azure Portal > Storage Account > Access Keys")
            connection_string = input("\nEnter your Azure Storage connection string: ").strip()
            
            if not connection_string:
                raise ValueError("Azure Storage connection string is required")
        
        self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        
        # Ensure container exists with public access
        try:
            container_client = self.blob_service_client.get_container_client(self.container_name)
            container_client.get_container_properties()
            print(f"✅ Using existing container: {self.container_name}")
        except:
            if not self.dry_run:
                from azure.storage.blob import PublicAccess
                container_client = self.blob_service_client.create_container(
                    self.container_name,
                    public_access=PublicAccess.Blob
                )
                print(f"✅ Created new container: {self.container_name} (with public access)")
    
    async def setup_mongodb(self):
        """Setup MongoDB connection"""
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        
        print(f"📦 Connecting to MongoDB...")
        print(f"   Database: {db_name}")
        
        self.mongo_client = await init_db(mongo_uri, db_name)
        print("✅ Connected to MongoDB")
    
    async def download_image(self, url: str) -> Optional[bytes]:
        """Download image from URL"""
        if not url:
            return None
            
        try:
            # Handle local file paths
            if url.startswith("/") and not url.startswith("http"):
                file_path = os.path.join(project_root, url.lstrip("/"))
                if os.path.exists(file_path):
                    with open(file_path, 'rb') as f:
                        return f.read()
                else:
                    print(f"   ⚠️  Local file not found: {file_path}")
                    return None
            
            # Handle HTTP URLs
            async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
                # Add auth headers for E2E if needed
                headers = {}
                if "objectstore.e2enetworks.net" in url:
                    # E2E might need auth headers
                    e2e_access_key = os.getenv("E2E_ACCESS_KEY_ID")
                    if e2e_access_key:
                        # Basic auth attempt
                        headers["User-Agent"] = "Mozilla/5.0"
                
                response = await client.get(url, headers=headers)
                
                if response.status_code == 200:
                    return response.content
                else:
                    print(f"   ⚠️  HTTP {response.status_code} for URL: {url}")
                    return None
                    
        except Exception as e:
            print(f"   ❌ Download error: {str(e)}")
            return None
    
    def generate_blob_name(self, item: Clothes, original_url: str) -> str:
        """Generate a meaningful blob name for the image"""
        # Extract original filename if possible
        if original_url:
            parsed = urlparse(original_url)
            original_filename = os.path.basename(parsed.path)
            
            # If it's already a good filename, keep it
            if original_filename and "." in original_filename:
                # Add prefix based on category if not already present
                category_prefix = f"{item.category}_" if item.category else ""
                if not original_filename.startswith(category_prefix):
                    return f"{category_prefix}{original_filename}"
                return original_filename
        
        # Fallback: create filename from SKU and category
        extension = ".jpg"  # Default extension
        if original_url and original_url.lower().endswith('.png'):
            extension = ".png"
        
        category = item.category.lower() if item.category else "item"
        return f"{category}_{item.sku}{extension}"
    
    async def upload_to_azure(self, image_data: bytes, blob_name: str) -> Optional[str]:
        """Upload image to Azure Blob Storage"""
        if self.dry_run:
            # In dry run, just return what the URL would be
            account_name = "customerconnect123"  # From your Azure URLs
            return f"https://{account_name}.blob.core.windows.net/{self.container_name}/{blob_name}"
        
        try:
            container_client = self.blob_service_client.get_container_client(self.container_name)
            blob_client = container_client.get_blob_client(blob_name)
            
            # Determine content type
            content_type = "image/jpeg"
            if blob_name.lower().endswith('.png'):
                content_type = "image/png"
            
            # Upload with content settings
            blob_client.upload_blob(
                image_data,
                overwrite=True,
                content_settings=ContentSettings(content_type=content_type)
            )
            
            # Return the public URL
            return blob_client.url
            
        except Exception as e:
            print(f"   ❌ Azure upload error: {str(e)}")
            return None
    
    async def verify_public_access(self, url: str) -> bool:
        """Verify if the URL is publicly accessible"""
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
                # Use HEAD request for efficiency
                response = await client.head(url)
                
                if response.status_code == 200:
                    print(f"   ✅ Public access verified")
                    return True
                else:
                    print(f"   ❌ Public access check failed (HTTP {response.status_code})")
                    return False
                    
        except Exception as e:
            print(f"   ❌ Public access check error: {str(e)}")
            return False
    
    async def backup_current_data(self):
        """Create a backup of current clothing data"""
        print("\n📋 Creating backup...")
        
        all_clothes = await Clothes.find_all().to_list()
        
        backup_data = []
        for item in all_clothes:
            # Use model_dump for Pydantic v2
            try:
                item_dict = item.model_dump()
            except AttributeError:
                # Fallback for older Pydantic versions
                item_dict = item.dict()
            
            # Convert non-serializable types
            for key, value in item_dict.items():
                # Handle ObjectId
                if hasattr(value, '__str__') and 'ObjectId' in str(type(value)):
                    item_dict[key] = str(value)
                # Handle datetime
                elif hasattr(value, 'isoformat'):
                    item_dict[key] = value.isoformat()
                # Handle lists that might contain ObjectIds
                elif isinstance(value, list):
                    item_dict[key] = [str(v) if hasattr(v, '__str__') and 'ObjectId' in str(type(v)) else v for v in value]
            
            backup_data.append(item_dict)
        
        # Save backup
        backup_filename = f"clothes_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(backup_filename, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Backup saved to: {backup_filename}")
        return backup_filename
    
    async def migrate_item(self, item: Clothes) -> Tuple[bool, str]:
        """Migrate a single item's image to Azure"""
        # Skip if already on Azure
        if item.main_image_url and "blob.core.windows.net" in item.main_image_url:
            return True, "Already on Azure"
        
        # Skip if no URL
        if not item.main_image_url:
            return False, "No image URL"
        
        print(f"   📥 Downloading from: {item.main_image_url[:50]}...")
        
        # Download image
        image_data = await self.download_image(item.main_image_url)
        if not image_data:
            return False, "Download failed"
        
        print(f"   ✅ Downloaded ({len(image_data):,} bytes)")
        
        # Generate blob name
        blob_name = self.generate_blob_name(item, item.main_image_url)
        print(f"   📤 Uploading as: {blob_name}")
        
        # Upload to Azure
        azure_url = await self.upload_to_azure(image_data, blob_name)
        if not azure_url:
            return False, "Upload failed"
        
        print(f"   ✅ Uploaded to Azure")
        print(f"   🔗 New URL: {azure_url}")
        
        # Verify public access
        if not self.dry_run:
            print(f"   🔍 Verifying public access...")
            is_public = await self.verify_public_access(azure_url)
            
            if not is_public:
                print(f"   ⚠️  Warning: URL may not be publicly accessible")
                # You can choose to fail here or continue with a warning
                # return False, "Public access verification failed"
        
        # Update MongoDB
        if not self.dry_run:
            item.main_image_url = azure_url
            if item.gallery_urls:
                item.gallery_urls = [azure_url]
            await item.save()
            print(f"   ✅ MongoDB updated")
        else:
            print(f"   🔍 [DRY RUN] Would update MongoDB")
        
        return True, "Success"
    
    async def migrate_all(self):
        """Migrate all clothing items"""
        try:
            # Setup connections
            await self.setup_azure()
            await self.setup_mongodb()
            
            # Create backup
            if not self.dry_run:
                backup_file = await self.backup_current_data()
            
            # Get all clothes
            all_clothes = await Clothes.find_all().to_list()
            self.stats["total"] = len(all_clothes)
            
            print(f"\n🚀 Starting migration of {self.stats['total']} items")
            if self.dry_run:
                print("   🔍 DRY RUN MODE - No changes will be made")
            print("-" * 60)
            
            # Process each item
            for idx, item in enumerate(all_clothes, 1):
                print(f"\n[{idx}/{self.stats['total']}] {item.name} (SKU: {item.sku})")
                
                success, message = await self.migrate_item(item)
                
                if success:
                    if message == "Already on Azure":
                        self.stats["already_azure"] += 1
                        print(f"   ⏭️  {message}")
                    else:
                        self.stats["migrated"] += 1
                else:
                    if message == "No image URL":
                        self.stats["skipped"] += 1
                        print(f"   ⏭️  {message}")
                    else:
                        self.stats["failed"] += 1
                        self.failed_items.append({
                            "sku": item.sku,
                            "name": item.name,
                            "reason": message
                        })
                        print(f"   ❌ {message}")
            
            # Print summary
            self.print_summary()
            
            # Verify all Azure URLs after migration
            if not self.dry_run and self.stats["migrated"] > 0:
                print("\n🔍 Verifying all Azure URLs...")
                await self.verify_all_azure_urls()
            
        except Exception as e:
            print(f"\n❌ Migration error: {str(e)}")
            traceback.print_exc()
        
        finally:
            if self.mongo_client:
                self.mongo_client.close()
                print("\n✅ Database connection closed")
    
    async def verify_all_azure_urls(self):
        """Verify all Azure URLs are publicly accessible"""
        # Get all items with Azure URLs
        all_clothes = await Clothes.find(
            {"main_image_url": {"$regex": "blob.core.windows.net"}}
        ).to_list()
        
        print(f"Found {len(all_clothes)} items with Azure URLs to verify")
        
        public_count = 0
        private_count = 0
        
        for idx, item in enumerate(all_clothes, 1):
            print(f"\r   Checking {idx}/{len(all_clothes)}...", end="", flush=True)
            
            is_public = await self.verify_public_access(item.main_image_url)
            if is_public:
                public_count += 1
            else:
                private_count += 1
                print(f"\n   ⚠️  Not accessible: {item.name} (SKU: {item.sku})")
        
        print(f"\n\n✅ Public URLs: {public_count}")
        if private_count > 0:
            print(f"❌ Not accessible: {private_count}")
            print("\n⚠️  Some URLs are not publicly accessible!")
            print("   Check your Azure container's public access settings")
    
    def print_summary(self):
        """Print migration summary"""
        print("\n" + "=" * 60)
        print("📊 Migration Summary")
        print("=" * 60)
        print(f"Total items: {self.stats['total']}")
        print(f"✅ Migrated: {self.stats['migrated']}")
        print(f"⏭️  Already on Azure: {self.stats['already_azure']}")
        print(f"⏭️  Skipped (no URL): {self.stats['skipped']}")
        print(f"❌ Failed: {self.stats['failed']}")
        
        if self.failed_items:
            print(f"\n❌ Failed Items:")
            for item in self.failed_items:
                print(f"   - {item['name']} (SKU: {item['sku']}): {item['reason']}")
        
        if self.dry_run:
            print(f"\n🔍 This was a DRY RUN - no changes were made")
            print("   Run without --dry-run to perform actual migration")


async def verify_azure_setup():
    """Quick verification of Azure setup"""
    connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    
    if connection_string:
        print("✅ Azure Storage connection string found in .env")
        return True
    else:
        print("❌ Azure Storage connection string not found in .env")
        print("   You'll be prompted to enter it when running the migration")
        return False


async def verify_existing_azure_urls():
    """Verify all existing Azure URLs in MongoDB are publicly accessible"""
    print("🔍 Verifying Azure URLs in MongoDB")
    print("=" * 60)
    
    migrator = MongoDBToAzureMigrator(dry_run=True)
    
    try:
        await migrator.setup_mongodb()
        
        # Get all items with Azure URLs
        all_clothes = await Clothes.find(
            {"main_image_url": {"$regex": "blob.core.windows.net"}}
        ).to_list()
        
        if not all_clothes:
            print("No items with Azure URLs found in MongoDB")
            return
        
        print(f"Found {len(all_clothes)} items with Azure URLs\n")
        
        public_count = 0
        private_count = 0
        private_items = []
        
        for idx, item in enumerate(all_clothes, 1):
            print(f"[{idx}/{len(all_clothes)}] Checking {item.name} (SKU: {item.sku})")
            print(f"   URL: {item.main_image_url}")
            
            is_public = await migrator.verify_public_access(item.main_image_url)
            
            if is_public:
                public_count += 1
            else:
                private_count += 1
                private_items.append({
                    "sku": item.sku,
                    "name": item.name,
                    "url": item.main_image_url
                })
            
            print()  # Empty line for readability
        
        # Summary
        print("=" * 60)
        print("📊 Verification Summary")
        print("=" * 60)
        print(f"Total Azure URLs: {len(all_clothes)}")
        print(f"✅ Publicly accessible: {public_count}")
        print(f"❌ Not accessible: {private_count}")
        
        if private_items:
            print(f"\n❌ Items with non-public URLs:")
            for item in private_items:
                print(f"   - {item['name']} (SKU: {item['sku']})")
                print(f"     URL: {item['url']}")
            
            print("\n⚠️  To fix non-public URLs:")
            print("   1. Check Azure container public access settings")
            print("   2. Ensure container has 'Blob' or 'Container' public access level")
            print("   3. Re-run migration for failed items")
    
    finally:
        if migrator.mongo_client:
            migrator.mongo_client.close()


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Migrate MongoDB clothing images to Azure Blob Storage"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview migration without making changes"
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify Azure setup only"
    )
    parser.add_argument(
        "--check-urls",
        action="store_true",
        help="Check if existing Azure URLs are publicly accessible"
    )
    
    args = parser.parse_args()
    
    print("🔄 MongoDB to Azure Blob Storage Migration Tool")
    print("=" * 60)
    
    if args.verify:
        asyncio.run(verify_azure_setup())
    elif args.check_urls:
        asyncio.run(verify_existing_azure_urls())
    else:
        if args.dry_run:
            print("🔍 Running in DRY RUN mode - no changes will be made")
            response = input("\nContinue with dry run? (y/n): ")
        else:
            print("⚠️  This will download images and update MongoDB")
            response = input("\nContinue with migration? (y/n): ")
        
        if response.lower() == 'y':
            migrator = MongoDBToAzureMigrator(dry_run=args.dry_run)
            asyncio.run(migrator.migrate_all())
        else:
            print("Migration cancelled.")


if __name__ == "__main__":
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    main()