"""
View MongoDB Schema and Sample Data
Shows the structure of created collections
"""
import asyncio
import sys
import os
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
import json
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# MongoDB connection
MONGODB_URI = "mongodb+srv://naveen:1mFGyIaQNk59ATlj@customer-connect.cmdnf3p.mongodb.net/?retryWrites=true&w=majority&appName=customer-connect"
DB_NAME = "Client_db"

# Import models
from scripts.setup_mongodb_collections import User, CustomerProfile

async def view_schema():
    """View the database schema and sample data"""
    
    # Connect to MongoDB
    client = AsyncIOMotorClient(MONGODB_URI)
    
    # Initialize Beanie
    await init_beanie(
        database=client[DB_NAME],
        document_models=[User, CustomerProfile]
    )
    
    print("=" * 60)
    print("MONGODB SCHEMA OVERVIEW")
    print("=" * 60)
    print(f"Database: {DB_NAME}")
    print(f"Connection: MongoDB Atlas")
    print()
    
    # Get collection stats
    user_count = await User.count()
    profile_count = await CustomerProfile.count()
    
    print("COLLECTIONS:")
    print(f"- users: {user_count} documents")
    print(f"- customer_profiles: {profile_count} documents")
    print()
    
    # Show sample user document
    sample_user = await User.find_one()
    if sample_user:
        print("USERS COLLECTION SCHEMA:")
        print("-" * 30)
        user_dict = sample_user.model_dump()
        print(f"Sample User: {user_dict['name']} ({user_dict['phone_number']})")
        print()
        print("Fields:")
        for field, value in user_dict.items():
            field_type = type(value).__name__
            if isinstance(value, dict) and value:
                print(f"  {field}: {field_type} -> {list(value.keys())}")
            elif isinstance(value, list) and value:
                print(f"  {field}: {field_type}[{len(value)}] -> {type(value[0]).__name__}")
            else:
                print(f"  {field}: {field_type}")
        print()
    
    # Show sample profile document
    sample_profile = await CustomerProfile.find_one()
    if sample_profile:
        print("CUSTOMER_PROFILES COLLECTION SCHEMA:")
        print("-" * 40)
        profile_dict = sample_profile.model_dump()
        print(f"Sample Profile: {profile_dict['user_name']} ({profile_dict['phone_number']})")
        print()
        print("Fields:")
        for field, value in profile_dict.items():
            field_type = type(value).__name__
            if isinstance(value, dict) and value:
                print(f"  {field}: {field_type} -> {list(value.keys())}")
            elif isinstance(value, list) and value:
                print(f"  {field}: {field_type}[{len(value)}] -> {value}")
            else:
                print(f"  {field}: {field_type}")
        print()
    
    # Show indexes
    db = client[DB_NAME]
    users_collection = db["users"]
    profiles_collection = db["customer_profiles"]
    
    print("INDEXES:")
    print("-" * 10)
    
    print("Users collection indexes:")
    user_indexes = await users_collection.list_indexes().to_list(length=None)
    for idx in user_indexes:
        print(f"  - {idx['name']}: {idx['key']}")
    
    print("\nCustomer Profiles collection indexes:")
    profile_indexes = await profiles_collection.list_indexes().to_list(length=None)
    for idx in profile_indexes:
        print(f"  - {idx['name']}: {idx['key']}")
    
    print()
    
    # Show sample data insights
    print("DATA INSIGHTS:")
    print("-" * 15)
    
    # User insights
    users = await User.find().to_list()
    locations = [u.personal_info.get('location') for u in users if u.personal_info.get('location')]
    print(f"User locations: {set(locations)}")
    
    # Profile insights
    profiles = await CustomerProfile.find().to_list()
    segments = []
    for p in profiles:
        segments.extend(p.segments)
    print(f"Customer segments: {set(segments)}")
    
    loyalty_scores = [p.loyalty_score for p in profiles]
    avg_loyalty = sum(loyalty_scores) / len(loyalty_scores) if loyalty_scores else 0
    print(f"Average loyalty score: {avg_loyalty:.2f}")
    
    aov_values = [p.average_order_value for p in profiles]
    avg_aov = sum(aov_values) / len(aov_values) if aov_values else 0
    print(f"Average order value: ₹{avg_aov:.2f}")
    
    print()
    print("=" * 60)
    print("Schema overview complete!")
    
    # Close connection
    client.close()

if __name__ == "__main__":
    asyncio.run(view_schema())