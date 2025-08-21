#!/usr/bin/env python3
"""Simple script to check MongoDB data"""

import os
import sys
import asyncio

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def check_data():
    """Check MongoDB collections and data"""
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print("MongoDB Data Check")
    print("=" * 50)
    print(f"Database: {db_name}")
    print()
    
    client = AsyncIOMotorClient(mongo_uri)
    db = client[db_name]
    
    # Check cloths_collection_clothes
    collection_name = "cloths_collection_clothes"
    collection = db[collection_name]
    
    count = await collection.count_documents({})
    print(f"Collection: {collection_name}")
    print(f"Document count: {count}")
    
    if count > 0:
        print("\nDocuments in collection:")
        async for doc in collection.find():
            print(f"\n- SKU: {doc.get('sku')}")
            print(f"  Name: {doc.get('name')}")
            print(f"  Category: {doc.get('category')}")
            print(f"  Price: ${doc.get('price')}")
            print(f"  Image: {doc.get('main_image_url', 'No image')}")
    else:
        print("\nNo documents found in collection.")
        print("\nTrying to add sample data...")
        
        # Add one sample item
        sample_item = {
            "sku": "TSH001",
            "name": "Classic Cotton T-Shirt",
            "category": "tshirt",
            "subcategory": "casual",
            "brand": "Urban Style",
            "price": 29.99,
            "available_sizes": ["S", "M", "L", "XL", "XXL"],
            "colors": ["Black", "White", "Navy Blue", "Gray"],
            "main_image_url": "/cloths_image/14556_00.jpg",
            "gallery_urls": ["/cloths_image/14556_00.jpg"],
            "tryon_ready": True,
            "description": "Premium quality cotton t-shirt",
            "material": "100% Cotton"
        }
        
        result = await collection.insert_one(sample_item)
        if result.inserted_id:
            print("Successfully added sample item!")
        else:
            print("Failed to add sample item.")
    
    # Check other collections
    print("\n" + "-" * 50)
    print("Other collections:")
    
    # Check orders
    orders_count = await db["cloths_collection_orders"].count_documents({})
    print(f"- cloths_collection_orders: {orders_count} documents")
    
    # Check users
    users_count = await db["cloths_collection_users"].count_documents({})
    print(f"- cloths_collection_users: {users_count} documents")
    
    # Check tryon sessions
    tryon_count = await db["cloths_collection_tryon_sessions"].count_documents({})
    print(f"- cloths_collection_tryon_sessions: {tryon_count} documents")
    
    client.close()
    print("\nDone!")


if __name__ == "__main__":
    asyncio.run(check_data())