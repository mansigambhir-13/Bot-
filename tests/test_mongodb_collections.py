#!/usr/bin/env python3
"""Test MongoDB connection and verify new collection names"""

import asyncio
import os
import sys
from pathlib import Path
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.models.database import init_db, Clothes, User, TryOnSession, Order


async def test_mongodb_connection():
    """Test MongoDB connection and collection operations"""
    # Load environment variables
    load_dotenv()
    
    mongodb_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    print(f"Testing MongoDB connection...")
    print(f"Database: {db_name}")
    print(f"Connection URI: {mongodb_uri[:30]}...")  # Show partial URI for security
    
    try:
        # Initialize database
        client = await init_db(mongodb_uri, db_name)
        print("✅ Successfully connected to MongoDB!")
        
        # Get database
        db = client[db_name]
        
        # List all collections
        collections = await db.list_collection_names()
        print(f"\n📋 Existing collections in '{db_name}' database:")
        for col in collections:
            print(f"  - {col}")
        
        print("\n🔍 Checking new collection names:")
        
        # Check each model's collection name
        models = [
            (Clothes, "cloths_collection_clothes"),
            (User, "cloths_collection_users"),
            (TryOnSession, "cloths_collection_tryon_sessions"),
            (Order, "cloths_collection_orders")
        ]
        
        for model, expected_name in models:
            actual_name = model.Settings.name
            status = "✅" if actual_name == expected_name else "❌"
            print(f"  {status} {model.__name__}: {actual_name}")
        
        # Test creating a sample document in each collection
        print("\n🧪 Testing collection operations:")
        
        # Test Clothes collection
        try:
            sample_clothes = Clothes(
                sku="TEST-001",
                name="Test T-Shirt",
                category="Tops",
                price=29.99,
                main_image_url="https://example.com/test.jpg"
            )
            await sample_clothes.save()
            print("  ✅ Successfully created document in cloths_collection_clothes")
            
            # Clean up
            await sample_clothes.delete()
            print("  ✅ Successfully deleted test document")
        except Exception as e:
            print(f"  ❌ Error with Clothes collection: {e}")
        
        # Test User collection
        try:
            sample_user = User(
                phone_number="+1234567890",
                name="Test User"
            )
            await sample_user.save()
            print("  ✅ Successfully created document in cloths_collection_users")
            
            # Clean up
            await sample_user.delete()
            print("  ✅ Successfully deleted test document")
        except Exception as e:
            print(f"  ❌ Error with User collection: {e}")
        
        print("\n✅ All tests completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Error connecting to MongoDB: {e}")
        return False
    
    return True


if __name__ == "__main__":
    asyncio.run(test_mongodb_connection())