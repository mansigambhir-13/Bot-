#!/usr/bin/env python3
"""Debug MongoDB content directly"""

import os
import sys
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from dotenv import load_dotenv
import json

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

load_dotenv()


async def check_with_motor():
    """Check using Motor (async)"""
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print("MOTOR (Async) Check")
    print("="*50)
    
    client = AsyncIOMotorClient(mongo_uri)
    db = client[db_name]
    collection = db["cloths_collection_clothes"]
    
    # Count documents
    count = await collection.count_documents({})
    print(f"Document count: {count}")
    
    # Get all documents
    cursor = collection.find({})
    docs = await cursor.to_list(length=None)
    
    print(f"\nDocuments found: {len(docs)}")
    
    if docs:
        print("\nFirst document structure:")
        first_doc = docs[0]
        # Remove _id for display
        first_doc_copy = first_doc.copy()
        if '_id' in first_doc_copy:
            first_doc_copy['_id'] = str(first_doc_copy['_id'])
        print(json.dumps(first_doc_copy, indent=2, default=str))
        
        print("\nAll document SKUs:")
        for doc in docs:
            print(f"- SKU: {doc.get('sku', 'NO SKU')}, Name: {doc.get('name', 'NO NAME')}")
    
    client.close()


def check_with_pymongo():
    """Check using PyMongo (sync)"""
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print("\n\nPYMONGO (Sync) Check")
    print("="*50)
    
    client = MongoClient(mongo_uri)
    db = client[db_name]
    collection = db["cloths_collection_clothes"]
    
    # Count documents
    count = collection.count_documents({})
    print(f"Document count: {count}")
    
    # Get all documents
    docs = list(collection.find({}))
    
    print(f"\nDocuments found: {len(docs)}")
    
    if docs:
        print("\nFirst document fields:")
        first_doc = docs[0]
        for key in first_doc.keys():
            print(f"- {key}")
    
    client.close()


async def test_query_variations():
    """Test different query variations"""
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print("\n\nQuery Variations Test")
    print("="*50)
    
    client = AsyncIOMotorClient(mongo_uri)
    db = client[db_name]
    collection = db["cloths_collection_clothes"]
    
    # Test different queries
    queries = [
        ({}, "Empty filter"),
        ({"sku": "TSH001"}, "Find by SKU"),
        ({"category": "tshirt"}, "Find by category"),
        ({"price": {"$lte": 50}}, "Price less than 50")
    ]
    
    for query, desc in queries:
        count = await collection.count_documents(query)
        print(f"{desc}: {count} documents")
    
    client.close()


if __name__ == "__main__":
    # Run async check
    asyncio.run(check_with_motor())
    
    # Run sync check
    check_with_pymongo()
    
    # Test queries
    asyncio.run(test_query_variations())