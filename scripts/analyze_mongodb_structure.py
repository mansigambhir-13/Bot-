"""
Comprehensive MongoDB Database Structure Analysis
Analyzes all databases, collections, and schemas in the MongoDB cluster
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
import json
from datetime import datetime
from typing import Dict, List, Any
import pprint

# MongoDB connection
MONGODB_URI = "mongodb+srv://naveen:1mFGyIaQNk59ATlj@customer-connect.cmdnf3p.mongodb.net/?retryWrites=true&w=majority&appName=customer-connect&tls=true&tlsAllowInvalidCertificates=true"

async def analyze_mongodb_structure():
    """Analyze complete MongoDB structure"""
    
    # Create async client
    client = AsyncIOMotorClient(MONGODB_URI)
    
    try:
        print("=" * 80)
        print("MONGODB CLUSTER STRUCTURE ANALYSIS")
        print("=" * 80)
        print(f"Timestamp: {datetime.now().isoformat()}")
        print(f"Connection URI: {MONGODB_URI.split('@')[1].split('?')[0]}")  # Hide credentials
        print()
        
        # 1. List all databases
        print("1. ALL DATABASES IN CLUSTER:")
        print("-" * 40)
        databases = await client.list_database_names()
        
        # Filter out system databases
        user_databases = [db for db in databases if db not in ['admin', 'local', 'config']]
        system_databases = [db for db in databases if db in ['admin', 'local', 'config']]
        
        print(f"User Databases ({len(user_databases)}):")
        for db in user_databases:
            print(f"  - {db}")
        
        print(f"\nSystem Databases ({len(system_databases)}):")
        for db in system_databases:
            print(f"  - {db}")
        print()
        
        # 2. Analyze Core_db
        print("2. CORE_DB COLLECTIONS:")
        print("-" * 40)
        if 'Core_db' in databases:
            core_db = client['Core_db']
            core_collections = await core_db.list_collection_names()
            
            print(f"Total collections in Core_db: {len(core_collections)}")
            for coll in sorted(core_collections):
                # Get collection stats
                stats = await core_db.command("collStats", coll)
                count = stats.get('count', 0)
                size = stats.get('size', 0) / 1024  # Convert to KB
                print(f"  - {coll}: {count} documents ({size:.2f} KB)")
        else:
            print("  Core_db not found in cluster")
        print()
        
        # 3. Analyze Client_db
        print("3. CLIENT_DB COLLECTIONS:")
        print("-" * 40)
        if 'Client_db' in databases:
            client_db = client['Client_db']
            client_collections = await client_db.list_collection_names()
            
            print(f"Total collections in Client_db: {len(client_collections)}")
            for coll in sorted(client_collections):
                # Get collection stats
                stats = await client_db.command("collStats", coll)
                count = stats.get('count', 0)
                size = stats.get('size', 0) / 1024  # Convert to KB
                print(f"  - {coll}: {count} documents ({size:.2f} KB)")
        else:
            print("  Client_db not found in cluster")
        print()
        
        # 4. Analyze 'users' collection schema
        print("4. USERS COLLECTION SCHEMA (Client_db):")
        print("-" * 40)
        if 'Client_db' in databases and 'users' in client_collections:
            users_coll = client_db['users']
            
            # Get sample documents
            sample_users = await users_coll.find().limit(5).to_list(length=5)
            
            if sample_users:
                # Analyze schema from samples
                schema = analyze_schema(sample_users)
                print_schema(schema, indent=2)
                
                # Show indexes
                print("\n  Indexes:")
                indexes = await users_coll.list_indexes().to_list(length=None)
                for idx in indexes:
                    print(f"    - {idx['name']}: {idx['key']}")
            else:
                print("  No documents found in users collection")
        else:
            print("  Users collection not found")
        print()
        
        # 5. Analyze 'customer_profiles' collection schema
        print("5. CUSTOMER_PROFILES COLLECTION SCHEMA (Client_db):")
        print("-" * 40)
        if 'Client_db' in databases and 'customer_profiles' in client_collections:
            profiles_coll = client_db['customer_profiles']
            
            # Get sample documents
            sample_profiles = await profiles_coll.find().limit(5).to_list(length=5)
            
            if sample_profiles:
                # Analyze schema from samples
                schema = analyze_schema(sample_profiles)
                print_schema(schema, indent=2)
                
                # Show indexes
                print("\n  Indexes:")
                indexes = await profiles_coll.list_indexes().to_list(length=None)
                for idx in indexes:
                    print(f"    - {idx['name']}: {idx['key']}")
            else:
                print("  No documents found in customer_profiles collection")
        else:
            print("  Customer_profiles collection not found")
        print()
        
        # 6. Check for followup-related collections
        print("6. FOLLOWUP-RELATED COLLECTIONS:")
        print("-" * 40)
        
        followup_keywords = ['followup', 'follow_up', 'reminder', 'notification', 'schedule', 'campaign']
        found_followup = False
        
        for db_name in user_databases:
            db = client[db_name]
            collections = await db.list_collection_names()
            
            for coll in collections:
                # Check if collection name contains any followup keywords
                if any(keyword in coll.lower() for keyword in followup_keywords):
                    found_followup = True
                    stats = await db.command("collStats", coll)
                    count = stats.get('count', 0)
                    print(f"  Found: {db_name}.{coll} ({count} documents)")
        
        if not found_followup:
            print("  No followup-related collections found in any database")
        print()
        
        # 7. Additional database insights
        print("7. ADDITIONAL INSIGHTS:")
        print("-" * 40)
        
        # Check all user databases for interesting collections
        all_collections = {}
        for db_name in user_databases:
            db = client[db_name]
            collections = await db.list_collection_names()
            all_collections[db_name] = collections
        
        print("All user collections by database:")
        for db_name, collections in all_collections.items():
            print(f"\n  {db_name}:")
            for coll in sorted(collections):
                print(f"    - {coll}")
        
        print("\n" + "=" * 80)
        print("Analysis complete!")
        
    except Exception as e:
        print(f"Error analyzing MongoDB structure: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close connection
        client.close()

def analyze_schema(documents: List[Dict]) -> Dict:
    """Analyze schema from sample documents"""
    schema = {}
    
    for doc in documents:
        merge_schema(schema, doc)
    
    return schema

def merge_schema(schema: Dict, doc: Dict, path: str = ""):
    """Merge document structure into schema"""
    for key, value in doc.items():
        current_path = f"{path}.{key}" if path else key
        
        if key not in schema:
            schema[key] = {
                'type': set(),
                'values': set() if isinstance(value, (str, int, float, bool)) else None,
                'nested': {} if isinstance(value, dict) else None,
                'array_types': set() if isinstance(value, list) else None
            }
        
        # Add type
        type_name = type(value).__name__
        if value is None:
            type_name = 'null'
        schema[key]['type'].add(type_name)
        
        # Handle different types
        if isinstance(value, dict):
            if schema[key]['nested'] is None:
                schema[key]['nested'] = {}
            merge_schema(schema[key]['nested'], value, current_path)
        
        elif isinstance(value, list) and value:
            # Analyze array contents
            for item in value:
                item_type = type(item).__name__
                schema[key]['array_types'].add(item_type)
                
                # If array contains objects, analyze their structure
                if isinstance(item, dict):
                    if 'array_nested' not in schema[key]:
                        schema[key]['array_nested'] = {}
                    merge_schema(schema[key]['array_nested'], item, f"{current_path}[]")
        
        elif isinstance(value, (str, int, float, bool)) and schema[key]['values'] is not None:
            # Collect sample values (limit to 5)
            if len(schema[key]['values']) < 5:
                schema[key]['values'].add(str(value))

def print_schema(schema: Dict, indent: int = 0):
    """Pretty print schema structure"""
    prefix = " " * indent
    
    for key, info in schema.items():
        types = ", ".join(sorted(info['type']))
        print(f"{prefix}{key}: {types}")
        
        # Show sample values
        if info['values'] and len(info['values']) > 0:
            values_str = ", ".join(sorted(list(info['values']))[:3])
            if len(info['values']) > 3:
                values_str += ", ..."
            print(f"{prefix}  Examples: {values_str}")
        
        # Show array types
        if info['array_types']:
            array_types = ", ".join(sorted(info['array_types']))
            print(f"{prefix}  Array contains: {array_types}")
        
        # Show nested structure
        if info['nested']:
            print(f"{prefix}  Nested fields:")
            print_schema(info['nested'], indent + 4)
        
        # Show array nested structure
        if 'array_nested' in info:
            print(f"{prefix}  Array item fields:")
            print_schema(info['array_nested'], indent + 4)

if __name__ == "__main__":
    asyncio.run(analyze_mongodb_structure())