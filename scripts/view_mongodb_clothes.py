#!/usr/bin/env python3
"""
Script to view current clothes data in MongoDB
"""

import os
import sys
import asyncio
from typing import Optional

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from motor.motor_asyncio import AsyncIOMotorClient
from src.models.database import Clothes, init_db
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()


async def view_clothes_data(
    limit: Optional[int] = None,
    category: Optional[str] = None,
    show_urls_only: bool = False
):
    """View clothes data from MongoDB"""
    
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print("📦 MongoDB Clothes Collection Viewer")
    print("="*60)
    print(f"Database: {db_name}")
    print(f"Collection: cloths_collection_clothes")
    
    client = None
    try:
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        
        # Build query
        query = {}
        if category:
            query["category"] = category
            print(f"Filter: category = {category}")
        
        # Get clothes
        clothes_query = Clothes.find(query)
        if limit:
            clothes_query = clothes_query.limit(limit)
        
        all_clothes = await clothes_query.to_list()
        
        print(f"\nFound {len(all_clothes)} items")
        print("-"*60)
        
        # Display data
        for idx, item in enumerate(all_clothes, 1):
            if show_urls_only:
                # URL-focused view
                print(f"\n{idx}. {item.name} (SKU: {item.sku})")
                print(f"   URL: {item.main_image_url}")
                
                # Check URL type
                if item.main_image_url:
                    if item.main_image_url.startswith("http"):
                        if any(s in item.main_image_url for s in ["s3", "amazonaws", "objectstore"]):
                            print("   Type: ☁️  S3 URL")
                        else:
                            print("   Type: 🌐 HTTP URL")
                    elif item.main_image_url.startswith("/"):
                        print("   Type: 📁 Local path")
                    else:
                        print("   Type: ❓ Unknown")
                else:
                    print("   Type: ❌ No URL")
            else:
                # Full data view
                print(f"\n{idx}. {item.name}")
                print(f"   SKU: {item.sku}")
                print(f"   Category: {item.category}")
                print(f"   Price: ${item.price}")
                print(f"   Sizes: {', '.join(item.available_sizes)}")
                print(f"   Colors: {', '.join(item.colors)}")
                print(f"   Image URL: {item.main_image_url}")
                print(f"   Try-on Ready: {'Yes' if item.tryon_ready else 'No'}")
                
                if item.description:
                    print(f"   Description: {item.description[:100]}...")
        
        # Summary statistics
        print("\n" + "="*60)
        print("📊 Summary Statistics:")
        
        # Count by category
        categories = {}
        url_types = {
            "s3": 0,
            "http": 0,
            "local": 0,
            "none": 0
        }
        
        for item in all_clothes:
            # Category count
            if item.category:
                categories[item.category] = categories.get(item.category, 0) + 1
            
            # URL type count
            if not item.main_image_url:
                url_types["none"] += 1
            elif item.main_image_url.startswith("http"):
                if any(s in item.main_image_url for s in ["s3", "amazonaws", "objectstore"]):
                    url_types["s3"] += 1
                else:
                    url_types["http"] += 1
            elif item.main_image_url.startswith("/"):
                url_types["local"] += 1
        
        print("\n📂 By Category:")
        for cat, count in categories.items():
            print(f"   {cat}: {count}")
        
        print("\n🔗 By URL Type:")
        print(f"   S3 URLs: {url_types['s3']}")
        print(f"   HTTP URLs: {url_types['http']}")
        print(f"   Local paths: {url_types['local']}")
        print(f"   No URL: {url_types['none']}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        if client:
            client.close()


async def export_to_json(filename: str = "clothes_data.json"):
    """Export clothes data to JSON file"""
    
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print(f"📤 Exporting clothes data to {filename}")
    
    client = None
    try:
        # Initialize database
        client = await init_db(mongo_uri, db_name)
        
        # Get all clothes
        all_clothes = await Clothes.find_all().to_list()
        
        # Convert to dictionaries
        clothes_data = []
        for item in all_clothes:
            item_dict = item.dict()
            # Convert ObjectId to string
            if "_id" in item_dict:
                item_dict["_id"] = str(item_dict["_id"])
            # Convert datetime to string
            if "created_at" in item_dict and item_dict["created_at"]:
                item_dict["created_at"] = item_dict["created_at"].isoformat()
            clothes_data.append(item_dict)
        
        # Save to file
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(clothes_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Exported {len(clothes_data)} items to {filename}")
        
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="View MongoDB clothes data")
    parser.add_argument(
        "--limit",
        type=int,
        help="Limit number of items to display"
    )
    parser.add_argument(
        "--category",
        help="Filter by category"
    )
    parser.add_argument(
        "--urls-only",
        action="store_true",
        help="Show only URLs"
    )
    parser.add_argument(
        "--export",
        help="Export to JSON file"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    if args.export:
        asyncio.run(export_to_json(args.export))
    else:
        asyncio.run(view_clothes_data(
            limit=args.limit,
            category=args.category,
            show_urls_only=args.urls_only
        ))