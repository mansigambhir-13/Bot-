#!/usr/bin/env python3
"""
Script to populate clothes collection with sample data and upload images to S3
"""

import os
import sys
import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Any
import random

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from src.models.database import Clothes, init_db
from src.services.image_service import ImageService
# S3BucketManager removed - buckets are set up manually in E2E Networks
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Sample clothing data with realistic details
CLOTHING_DATA = [
    {
        "image": "14556_00.jpg",
        "sku": "TSH001",
        "name": "Classic Cotton T-Shirt",
        "category": "tshirt",
        "subcategory": "casual",
        "brand": "Urban Style",
        "price": 29.99,
        "available_sizes": ["S", "M", "L", "XL", "XXL"],
        "colors": ["Black", "White", "Navy Blue", "Gray"],
        "description": "Premium quality cotton t-shirt with a comfortable fit. Perfect for everyday wear.",
        "material": "100% Cotton"
    },
    {
        "image": "14571_00.jpg",
        "sku": "SHT002",
        "name": "Formal Business Shirt",
        "category": "shirt",
        "subcategory": "formal",
        "brand": "Executive Wear",
        "price": 59.99,
        "available_sizes": ["S", "M", "L", "XL", "XXL"],
        "colors": ["White", "Light Blue", "Pink"],
        "description": "Elegant formal shirt with a crisp finish. Ideal for office and business meetings.",
        "material": "Cotton Blend"
    },
    {
        "image": "14572_00.jpg",
        "sku": "DRS003",
        "name": "Summer Floral Dress",
        "category": "dress",
        "subcategory": "casual",
        "brand": "Fashion Forward",
        "price": 79.99,
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "colors": ["Floral Print", "Blue", "Pink"],
        "description": "Light and breezy summer dress with beautiful floral patterns. Perfect for casual outings.",
        "material": "Polyester Blend"
    },
    {
        "image": "14583_00.jpg",
        "sku": "JKT004",
        "name": "Denim Jacket",
        "category": "jacket",
        "subcategory": "casual",
        "brand": "Street Style",
        "price": 89.99,
        "available_sizes": ["S", "M", "L", "XL", "XXL"],
        "colors": ["Blue Denim", "Black Denim", "Light Wash"],
        "description": "Classic denim jacket with modern styling. A versatile addition to any wardrobe.",
        "material": "Denim"
    },
    {
        "image": "14586_00.jpg",
        "sku": "TOP005",
        "name": "Elegant Blouse",
        "category": "top",
        "subcategory": "formal",
        "brand": "Chic Collection",
        "price": 49.99,
        "available_sizes": ["XS", "S", "M", "L", "XL"],
        "colors": ["Cream", "Black", "Maroon", "Navy"],
        "description": "Sophisticated blouse with intricate detailing. Perfect for both office and evening wear.",
        "material": "Silk Blend"
    }
]


async def populate_clothes_collection():
    """Populate the clothes collection with sample data and upload images to S3"""
    try:
        # Initialize MongoDB connection
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        
        print(f"Connecting to MongoDB: {mongo_uri}")
        print(f"Database: {db_name}")
        
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        
        print("\nInitialized database connection")
        
        # Initialize image service (buckets are already set up manually)
        print("\n🔧 Initializing image service...")
        image_service = ImageService()
        print("   ✅ ImageService ready (using existing E2E buckets)")
        
        # Get the base path for images
        image_base_path = os.path.join(project_root, "cloths_image")
        
        # Clear existing clothes (optional - comment out if you want to keep existing data)
        # await Clothes.delete_all()
        # print("Cleared existing clothes collection")
        
        # Add each clothing item
        for idx, item_data in enumerate(CLOTHING_DATA):
            # Construct full image path
            image_path = os.path.join(image_base_path, item_data["image"])
            
            # Default URL
            image_url = f"/cloths_image/{item_data['image']}"
            
            # Check if image file exists and upload to S3
            if os.path.exists(image_path):
                try:
                    print(f"\n📤 Uploading image for {item_data['name']}...")
                    
                    # Read image file
                    with open(image_path, 'rb') as f:
                        image_data = f.read()
                    
                    # Upload to S3
                    s3_url = await image_service.upload_clothes_image(
                        item_data["sku"],
                        image_data
                    )
                    
                    print(f"   ✅ Uploaded to S3: {s3_url}")
                    image_url = s3_url
                    
                except Exception as upload_error:
                    print(f"   ⚠️  Failed to upload to S3: {upload_error}")
                    print(f"   Using local path as fallback")
            else:
                print(f"⚠️  Warning: Image file not found: {image_path}")
            
            # Create Clothes document
            clothes = Clothes(
                sku=item_data["sku"],
                name=item_data["name"],
                category=item_data["category"],
                subcategory=item_data["subcategory"],
                brand=item_data["brand"],
                price=item_data["price"],
                available_sizes=item_data["available_sizes"],
                colors=item_data["colors"],
                main_image_url=image_url,
                gallery_urls=[image_url],  # Single image for now
                tryon_ready=True,  # All items are try-on ready
                description=item_data["description"],
                material=item_data["material"],
                created_at=datetime.now(timezone.utc)
            )
            
            # Save to database
            await clothes.insert()
            
            print(f"\n✅ Added: {item_data['name']}")
            print(f"   SKU: {item_data['sku']}")
            print(f"   Category: {item_data['category']}")
            print(f"   Price: ${item_data['price']}")
            print(f"   Image: {image_url}")
        
        # Test public access for one of the images
        if bucket_results.get("clothes"):
            print("\n🧪 Testing public access...")
            test_url = await bucket_manager.test_public_upload(
                bucket_manager.clothes_bucket
            )
            if test_url:
                print(f"   ✅ Test URL (should be publicly accessible): {test_url}")
            else:
                print(f"   ❌ Public access test failed")
        
        # Verify the data was added
        count = await Clothes.count()
        print(f"\n🎉 Successfully added {len(CLOTHING_DATA)} items to the clothes collection!")
        print(f"📊 Total items in collection: {count}")
        
        # Display sample queries
        print("\n📝 Sample queries to test:")
        print("1. 'Show me t-shirts'")
        print("2. 'I want to try on the denim jacket'")
        print("3. 'Show me dresses under $100'")
        print("4. 'What formal shirts do you have?'")
        print("5. 'Show me all jackets'")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Close the connection
        if 'client' in locals():
            client.close()
            print("\nClosed MongoDB connection")


async def check_existing_data():
    """Check what's already in the collection"""
    try:
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        
        client = await init_db(mongo_uri, db_name)
        
        # Get all existing clothes
        existing_clothes = await Clothes.find_all().to_list()
        
        if existing_clothes:
            print(f"\n📦 Found {len(existing_clothes)} existing items:")
            for item in existing_clothes:
                print(f"  - {item.name} (SKU: {item.sku})")
            
            response = input("\nDo you want to add more items? (y/n): ")
            return response.lower() == 'y'
        else:
            print("\n📦 No existing items found. Proceeding to add new items.")
            return True
            
    except Exception as e:
        print(f"Error checking existing data: {e}")
        return True
    finally:
        if 'client' in locals():
            client.close()


if __name__ == "__main__":
    # Fix for Windows console encoding
    import sys
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    print("🛍️  Clothing Collection Population Script")
    print("="*50)
    
    # Run the async function
    loop = asyncio.get_event_loop()
    
    # Check existing data first
    should_continue = loop.run_until_complete(check_existing_data())
    
    if should_continue:
        loop.run_until_complete(populate_clothes_collection())
    else:
        print("\n👋 Exiting without adding new items.")