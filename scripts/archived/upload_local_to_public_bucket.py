#!/usr/bin/env python3
"""
Upload local clothing images to the public cloths-data bucket and update MongoDB
"""

import os
import sys
import asyncio
import aioboto3
import httpx
from typing import Optional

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


async def upload_local_images_to_public_bucket():
    """Upload local clothing images to the public cloths-data bucket"""
    
    print("🚀 Uploading Local Images to Public cloths-data Bucket")
    print("="*70)
    
    # Configuration
    access_key = os.getenv("E2E_ACCESS_KEY") or os.getenv("S3_ACCESS_KEY_ID")
    secret_key = os.getenv("E2E_SECRET_KEY") or os.getenv("S3_SECRET_ACCESS_KEY")
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    
    public_bucket = "cloths-data"
    public_base_url = f"https://objectstore.e2enetworks.net/{public_bucket}"
    
    print(f"📦 Target bucket: {public_bucket}")
    print(f"🔗 Public URL base: {public_base_url}")
    print()
    
    if not all([access_key, secret_key, endpoint_url]):
        print("❌ Missing E2E credentials")
        return
    
    # Get local images path
    local_images_path = os.path.join(project_root, "cloths_image")
    if not os.path.exists(local_images_path):
        print(f"❌ Local images directory not found: {local_images_path}")
        return
    
    print(f"📁 Local images path: {local_images_path}")
    
    # Create session
    session = aioboto3.Session(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name='us-east-1'
    )
    
    # Initialize database
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "Onestep")
    client = None
    
    try:
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes with local paths
        all_clothes = await Clothes.find_all().to_list()
        local_path_items = [item for item in all_clothes if item.main_image_url and item.main_image_url.startswith("/")]
        
        print(f"Found {len(local_path_items)} items with local image paths")
        print("-" * 70)
        
        uploaded_count = 0
        failed_count = 0
        
        async with session.client('s3', endpoint_url=endpoint_url) as s3:
            # Test bucket access first
            try:
                await s3.head_bucket(Bucket=public_bucket)
                print(f"✅ Public bucket '{public_bucket}' is accessible")
            except Exception as e:
                print(f"❌ Cannot access public bucket '{public_bucket}': {e}")
                return
            
            for idx, item in enumerate(local_path_items, 1):
                print(f"\n[{idx}/{len(local_path_items)}] {item.name} (SKU: {item.sku})")
                
                # Extract filename from local path
                if item.main_image_url.startswith("/cloths_image/"):
                    filename = item.main_image_url.replace("/cloths_image/", "")
                else:
                    filename = os.path.basename(item.main_image_url)
                
                local_file_path = os.path.join(local_images_path, filename)
                
                if not os.path.exists(local_file_path):
                    print(f"   ❌ Local file not found: {filename}")
                    failed_count += 1
                    continue
                
                # Read local image
                try:
                    with open(local_file_path, 'rb') as f:
                        image_data = f.read()
                    
                    print(f"   📁 Found local file: {filename} ({len(image_data)} bytes)")
                    
                    # Create S3 key
                    s3_key = f"clothes/{item.sku}.jpg"
                    
                    # Upload to S3 with public-read ACL
                    await s3.put_object(
                        Bucket=public_bucket,
                        Key=s3_key,
                        Body=image_data,
                        ContentType='image/jpeg',
                        ACL='public-read'
                    )
                    
                    # Generate public URL
                    public_url = f"{public_base_url}/{s3_key}"
                    print(f"   ✅ Uploaded: {public_url}")
                    
                    # Update MongoDB
                    item.main_image_url = public_url
                    item.gallery_urls = [public_url]
                    await item.save()
                    
                    uploaded_count += 1
                    
                except Exception as e:
                    print(f"   ❌ Upload failed: {e}")
                    failed_count += 1
        
        print(f"\n{'='*70}")
        print(f"📊 Upload Summary:")
        print(f"   ✅ Successfully uploaded: {uploaded_count}")
        print(f"   ❌ Failed uploads: {failed_count}")
        print(f"   📊 Total processed: {len(local_path_items)}")
        
        return uploaded_count > 0
        
    finally:
        if client:
            client.close()


async def test_public_access():
    """Test that uploaded images are publicly accessible"""
    
    print("\n🧪 Testing Public Access")
    print("="*70)
    
    public_base_url = "https://objectstore.e2enetworks.net/cloths-data"
    
    # Initialize database to get sample URLs
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "Onestep")
    client = None
    
    try:
        client = await init_db(mongo_uri, db_name)
        
        # Get items with cloths-data URLs
        all_clothes = await Clothes.find_all().to_list()
        public_items = [item for item in all_clothes if item.main_image_url and "cloths-data" in item.main_image_url]
        
        if not public_items:
            print("❌ No items found with cloths-data URLs")
            return
        
        print(f"Testing {min(5, len(public_items))} uploaded images...")
        
        accessible_count = 0
        
        async with httpx.AsyncClient(timeout=10.0) as http_client:
            for item in public_items[:5]:
                try:
                    response = await http_client.head(item.main_image_url)
                    if response.status_code == 200:
                        print(f"✅ {item.name}: {item.main_image_url}")
                        accessible_count += 1
                    else:
                        print(f"❌ {item.name}: HTTP {response.status_code}")
                except Exception as e:
                    print(f"❌ {item.name}: Error - {e}")
        
        if accessible_count > 0:
            print(f"\n✅ Public access is working! ({accessible_count}/{min(5, len(public_items))} URLs accessible)")
            
            # Test the specific public URL format
            print(f"\n🔗 Your public URL pattern:")
            print(f"   Base: {public_base_url}")
            print(f"   Images: {public_base_url}/clothes/[SKU].jpg")
            print(f"   Example: {public_base_url}/clothes/TSH001.jpg")
            
        else:
            print(f"\n❌ Public access is not working")
            print("Please check that the cloths-data bucket has public download access enabled")
            
    finally:
        if client:
            client.close()


async def create_test_image():
    """Create and upload a test image to verify everything works"""
    
    print("\n🎨 Creating Test Image")
    print("="*70)
    
    # Create a test image
    from PIL import Image, ImageDraw, ImageFont
    import io
    
    img = Image.new('RGB', (400, 300), color='lightblue')
    draw = ImageDraw.Draw(img)
    
    # Add text
    text_lines = [
        "E2E Public Bucket Test",
        "cloths-data bucket",
        f"Generated: {asyncio.get_event_loop().time():.0f}"
    ]
    
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except:
        font = ImageFont.load_default()
    
    y_pos = 50
    for line in text_lines:
        draw.text((50, y_pos), line, fill='darkblue', font=font)
        y_pos += 50
    
    # Convert to bytes
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='JPEG', quality=90)
    test_image_data = img_bytes.getvalue()
    
    # Upload to public bucket
    access_key = os.getenv("E2E_ACCESS_KEY") or os.getenv("S3_ACCESS_KEY_ID")
    secret_key = os.getenv("E2E_SECRET_KEY") or os.getenv("S3_SECRET_ACCESS_KEY")
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    
    session = aioboto3.Session(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name='us-east-1'
    )
    
    test_key = "test/public_test.jpg"
    public_url = f"https://objectstore.e2enetworks.net/cloths-data/{test_key}"
    
    try:
        async with session.client('s3', endpoint_url=endpoint_url) as s3:
            await s3.put_object(
                Bucket="cloths-data",
                Key=test_key,
                Body=test_image_data,
                ContentType='image/jpeg',
                ACL='public-read'
            )
        
        print(f"✅ Test image uploaded: {public_url}")
        
        # Test public access
        async with httpx.AsyncClient() as client:
            response = await client.get(public_url)
            if response.status_code == 200:
                print("✅ Test image is publicly accessible!")
                print(f"\n🎯 Public URL format confirmed:")
                print(f"   {public_url}")
            else:
                print(f"❌ Test image returned HTTP {response.status_code}")
        
    except Exception as e:
        print(f"❌ Test image creation failed: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Upload local images to public bucket")
    parser.add_argument(
        "--test-only",
        action="store_true",
        help="Only run tests, don't upload"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    if args.test_only:
        asyncio.run(test_public_access())
        asyncio.run(create_test_image())
    else:
        # Full process
        success = asyncio.run(upload_local_images_to_public_bucket())
        
        if success:
            asyncio.run(test_public_access())
            asyncio.run(create_test_image())
            
            print(f"\n✅ Migration to public bucket complete!")
            print(f"\n💡 Next steps:")
            print(f"1. Update your .env file:")
            print(f"   S3_CLOTHES_BUCKET=cloths-data")
            print(f"2. Test WhatsApp bot with clothing queries")
            print(f"3. Verify images display in WhatsApp messages")
        else:
            print(f"\n❌ No images were uploaded. Please check the errors above.")