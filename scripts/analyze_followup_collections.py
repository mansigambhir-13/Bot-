"""
Detailed analysis of followup-related collections in both MongoDB clusters
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import json
from datetime import datetime
from typing import Dict, List, Any
import pprint

# MongoDB connections
CUSTOMER_CONNECT_URI = "mongodb+srv://naveen:1mFGyIaQNk59ATlj@customer-connect.cmdnf3p.mongodb.net/?retryWrites=true&w=majority&appName=customer-connect&tls=true&tlsAllowInvalidCertificates=true"
ONESTEP_URI = "mongodb+srv://osho-test:abggyLnmlyOpl7Tg@osho-testing-cluster1.ro6lpsr.mongodb.net/Onestep"

async def analyze_followup_collections():
    """Analyze followup collections in both clusters"""
    
    # Create clients
    customer_client = AsyncIOMotorClient(CUSTOMER_CONNECT_URI)
    onestep_client = AsyncIOMotorClient(ONESTEP_URI)
    
    try:
        print("=" * 80)
        print("FOLLOWUP SYSTEM ANALYSIS - BOTH CLUSTERS")
        print("=" * 80)
        print(f"Timestamp: {datetime.now().isoformat()}")
        print()
        
        # 1. Analyze Onestep followup_events collection
        print("1. ONESTEP CLUSTER - FOLLOWUP_EVENTS COLLECTION:")
        print("-" * 40)
        
        onestep_db = onestep_client['Onestep']
        followup_coll = onestep_db['followup_events']
        
        # Check if collection exists and has documents
        count = await followup_coll.count_documents({})
        print(f"Total documents in followup_events: {count}")
        
        # Get indexes
        print("\nIndexes:")
        indexes = await followup_coll.list_indexes().to_list(length=None)
        for idx in indexes:
            print(f"  - {idx['name']}: {idx['key']}")
        
        # Try to find any document to understand schema
        print("\nSearching for any documents...")
        sample_doc = await followup_coll.find_one({})
        if sample_doc:
            print("Sample document found:")
            print(json.dumps(sample_doc, indent=2, default=str))
        else:
            print("No documents found in collection")
        
        # 2. Check Onestep customer_profiles
        print("\n2. ONESTEP CLUSTER - CUSTOMER_PROFILES:")
        print("-" * 40)
        
        profiles_coll = onestep_db['customer_profiles']
        profile_count = await profiles_coll.count_documents({})
        print(f"Total documents in customer_profiles: {profile_count}")
        
        if profile_count > 0:
            sample_profile = await profiles_coll.find_one({})
            print("\nSample customer profile:")
            print(json.dumps(sample_profile, indent=2, default=str))
        
        # 3. Check Onestep users collection
        print("\n3. ONESTEP CLUSTER - USERS:")
        print("-" * 40)
        
        users_coll = onestep_db['users']
        user_count = await users_coll.count_documents({})
        print(f"Total documents in users: {user_count}")
        
        if user_count > 0:
            sample_user = await users_coll.find_one({})
            print("\nSample user document:")
            print(json.dumps(sample_user, indent=2, default=str))
        
        # 4. Analyze Customer Connect Client_db
        print("\n4. CUSTOMER CONNECT CLUSTER - CLIENT_DB:")
        print("-" * 40)
        
        client_db = customer_client['Client_db']
        
        # Users collection
        users_coll_cc = client_db['users']
        user_count_cc = await users_coll_cc.count_documents({})
        print(f"Total users in Client_db: {user_count_cc}")
        
        if user_count_cc > 0:
            sample_user_cc = await users_coll_cc.find_one({})
            print("\nSample user from Client_db:")
            print(json.dumps(sample_user_cc, indent=2, default=str))
        
        # Customer profiles collection
        profiles_coll_cc = client_db['customer_profiles']
        profile_count_cc = await profiles_coll_cc.count_documents({})
        print(f"\nTotal customer_profiles in Client_db: {profile_count_cc}")
        
        if profile_count_cc > 0:
            sample_profile_cc = await profiles_coll_cc.find_one({})
            print("\nSample customer_profile from Client_db:")
            print(json.dumps(sample_profile_cc, indent=2, default=str))
        
        # 5. Check for any other followup-related collections
        print("\n5. SEARCHING FOR OTHER FOLLOWUP COLLECTIONS:")
        print("-" * 40)
        
        # Check all databases in Onestep cluster
        onestep_dbs = await onestep_client.list_database_names()
        for db_name in onestep_dbs:
            if db_name not in ['admin', 'local', 'config']:
                db = onestep_client[db_name]
                collections = await db.list_collection_names()
                for coll in collections:
                    if 'follow' in coll.lower() or 'campaign' in coll.lower() or 'reminder' in coll.lower():
                        print(f"Found: {db_name}.{coll}")
        
        print("\n" + "=" * 80)
        print("Analysis complete!")
        
    except Exception as e:
        print(f"Error analyzing followup collections: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close connections
        customer_client.close()
        onestep_client.close()

if __name__ == "__main__":
    asyncio.run(analyze_followup_collections())