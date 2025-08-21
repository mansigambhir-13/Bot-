#!/usr/bin/env python3
"""Check MongoDB collections and data"""

import os
import sys
import asyncio
from datetime import datetime

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()


async def check_collections_async():
    """Check collections using async Motor"""
    try:
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        
        print("="*60)
        print("MONGODB CONNECTION CHECK (ASYNC)")
        print("="*60)
        print(f"URI: {mongo_uri[:30]}...")
        print(f"Database: {db_name}")
        print()
        
        # Connect using Motor (async)
        client = AsyncIOMotorClient(mongo_uri)
        db = client[db_name]
        
        # List all collections
        collections = await db.list_collection_names()
        print(f"Collections in '{db_name}' database:")
        for idx, coll in enumerate(collections, 1):
            print(f"  {idx}. {coll}")
        
        print()
        
        # Check specific collections
        clothes_collections = [
            "cloths_collection_clothes",
            "clothes",
            "clothing",
            "cloths",
            "products"
        ]
        
        print("Checking for clothes-related collections:")
        for coll_name in clothes_collections:
            if coll_name in collections:
                count = await db[coll_name].count_documents({})
                print(f"  ✓ {coll_name}: {count} documents")
                
                # Show sample documents
                if count > 0:
                    print(f"    Sample documents from {coll_name}:")
                    async for doc in db[coll_name].find().limit(2):
                        # Remove _id for cleaner display
                        doc.pop('_id', None)
                        print(f"    - SKU: {doc.get('sku', 'N/A')}, Name: {doc.get('name', 'N/A')}")
            else:
                print(f"  ✗ {coll_name}: Not found")
        
        # Check orders collection
        print("\nChecking orders collection:")
        orders_collections = [
            "cloths_collection_orders",
            "orders"
        ]
        
        for coll_name in orders_collections:
            if coll_name in collections:
                count = await db[coll_name].count_documents({})
                print(f"  ✓ {coll_name}: {count} documents")
        
        # Check users collection
        print("\nChecking users collection:")
        users_collections = [
            "cloths_collection_users",
            "users"
        ]
        
        for coll_name in users_collections:
            if coll_name in collections:
                count = await db[coll_name].count_documents({})
                print(f"  ✓ {coll_name}: {count} documents")
        
        client.close()
        
    except Exception as e:
        print(f"Error with async connection: {e}")
        import traceback
        traceback.print_exc()


def check_collections_sync():
    """Check collections using sync PyMongo"""
    try:
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db_name = os.getenv("DB_NAME", "Onestep")
        
        print("\n" + "="*60)
        print("MONGODB CONNECTION CHECK (SYNC)")
        print("="*60)
        
        # Connect using PyMongo (sync)
        client = MongoClient(mongo_uri)
        db = client[db_name]
        
        # Test connection
        client.admin.command('ping')
        print("✓ Connection successful")
        
        # List databases
        print("\nAvailable databases:")
        for db_info in client.list_databases():
            print(f"  - {db_info['name']}")
        
        # List collections in current database
        collections = db.list_collection_names()
        print(f"\nCollections in '{db_name}':")
        if not collections:
            print("  (No collections found)")
        else:
            for coll in collections:
                count = db[coll].count_documents({})
                print(f"  - {coll}: {count} documents")
        
        client.close()
        
    except Exception as e:
        print(f"Error with sync connection: {e}")


def check_env_vars():
    """Check environment variables"""
    print("="*60)
    print("ENVIRONMENT VARIABLES CHECK")
    print("="*60)
    
    env_vars = [
        "MONGODB_URI",
        "DB_NAME",
        "REDIS_HOST",
        "REDIS_PORT"
    ]
    
    for var in env_vars:
        value = os.getenv(var)
        if value:
            if var == "MONGODB_URI" and len(value) > 50:
                print(f"{var}: {value[:30]}...{value[-20:]}")
            else:
                print(f"{var}: {value}")
        else:
            print(f"{var}: NOT SET")


if __name__ == "__main__":
    # Check environment first
    check_env_vars()
    
    # Try sync connection
    print()
    check_collections_sync()
    
    # Try async connection
    print()
    asyncio.run(check_collections_async())