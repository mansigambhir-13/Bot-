#!/usr/bin/env python3
"""
Simple script to populate clothes collection without emojis
"""

import os
import sys
import asyncio
from datetime import datetime, timezone

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from src.models.database import Clothes, init_db
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Sample clothing data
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


async def main():
    """Populate the clothes collection"""
    try:
        # Initialize MongoDB connection
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        
        print(f"Connecting to MongoDB...")
        print(f"Database: {db_name}")
        
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        
        print("Connected to database")
        
        # Get the base path for images
        image_base_path = os.path.join(project_root, "cloths_image")
        
        # Check existing items
        existing_count = await Clothes.count()
        print(f"\nExisting items in collection: {existing_count}")
        
        # Add each clothing item
        added_count = 0
        for item_data in CLOTHING_DATA:
            try:
                # Check if SKU already exists
                existing = await Clothes.find_one(Clothes.sku == item_data["sku"])
                if existing:
                    print(f"[SKIP] {item_data['name']} - SKU already exists")
                    continue
                
                # Construct image path
                image_path = os.path.join(image_base_path, item_data["image"])
                image_url = f"/cloths_image/{item_data['image']}"
                
                # Verify the file exists
                if not os.path.exists(image_path):
                    print(f"[WARN] Image not found: {image_path}")
                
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
                    gallery_urls=[image_url],
                    tryon_ready=True,
                    description=item_data["description"],
                    material=item_data["material"],
                    created_at=datetime.now(timezone.utc)
                )
                
                # Save to database
                await clothes.insert()
                added_count += 1
                
                print(f"[OK] Added: {item_data['name']} (SKU: {item_data['sku']})")
                
            except Exception as e:
                print(f"[ERROR] Failed to add {item_data['name']}: {e}")
        
        # Final count
        final_count = await Clothes.count()
        print(f"\nSummary:")
        print(f"- Items added: {added_count}")
        print(f"- Total items in collection: {final_count}")
        
        print("\nSample queries to test:")
        print("1. 'Show me t-shirts'")
        print("2. 'I want to try on the denim jacket'")
        print("3. 'Show me dresses under $100'")
        print("4. 'What formal shirts do you have?'")
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if 'client' in locals():
            client.close()
            print("\nDatabase connection closed")


if __name__ == "__main__":
    asyncio.run(main())