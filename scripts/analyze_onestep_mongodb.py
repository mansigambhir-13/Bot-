"""
Analyze Onestep MongoDB Cluster for Followup Table Structure
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
import json
from datetime import datetime
from typing import Dict, List, Any
import pprint

# MongoDB connections
ONESTEP_URI = "mongodb+srv://osho-test:abggyLnmlyOpl7Tg@osho-testing-cluster1.ro6lpsr.mongodb.net/Onestep"

async def analyze_onestep_structure():
    """Analyze Onestep MongoDB structure for followup tables"""
    
    # Create async client
    client = AsyncIOMotorClient(ONESTEP_URI)
    
    try:
        print("=" * 80)
        print("ONESTEP MONGODB CLUSTER ANALYSIS - FOLLOWUP SYSTEM")
        print("=" * 80)
        print(f"Timestamp: {datetime.now().isoformat()}")
        print(f"Connection URI: {ONESTEP_URI.split('@')[1].split('?')[0]}")  # Hide credentials
        print()
        
        # 1. List all databases
        print("1. ALL DATABASES IN ONESTEP CLUSTER:")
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
        
        # 2. Analyze Onestep database
        print("2. ONESTEP DATABASE COLLECTIONS:")
        print("-" * 40)
        if 'Onestep' in databases:
            onestep_db = client['Onestep']
            collections = await onestep_db.list_collection_names()
            
            print(f"Total collections in Onestep: {len(collections)}")
            for coll in sorted(collections):
                # Get collection stats
                stats = await onestep_db.command("collStats", coll)
                count = stats.get('count', 0)
                size = stats.get('size', 0) / 1024  # Convert to KB
                print(f"  - {coll}: {count} documents ({size:.2f} KB)")
        else:
            print("  Onestep database not found in cluster")
        print()
        
        # 3. Find and analyze followup-related collections
        print("3. FOLLOWUP-RELATED COLLECTIONS:")
        print("-" * 40)
        
        followup_keywords = ['followup', 'follow_up', 'reminder', 'notification', 'schedule', 'campaign', 'events']
        found_followup_collections = []
        
        for db_name in user_databases:
            db = client[db_name]
            collections = await db.list_collection_names()
            
            for coll in collections:
                # Check if collection name contains any followup keywords
                if any(keyword in coll.lower() for keyword in followup_keywords):
                    found_followup_collections.append((db_name, coll))
                    stats = await db.command("collStats", coll)
                    count = stats.get('count', 0)
                    print(f"  Found: {db_name}.{coll} ({count} documents)")
        
        if not found_followup_collections:
            print("  No followup-related collections found")
        print()
        
        # 4. Analyze each followup collection schema
        for db_name, coll_name in found_followup_collections:
            print(f"\n4. SCHEMA ANALYSIS: {db_name}.{coll_name}")
            print("-" * 40)
            
            db = client[db_name]
            collection = db[coll_name]
            
            # Get sample documents
            sample_docs = await collection.find().limit(10).to_list(length=10)
            
            if sample_docs:
                # Analyze schema
                schema = analyze_schema(sample_docs)
                print_schema(schema, indent=2)
                
                # Show indexes
                print("\n  Indexes:")
                indexes = await collection.list_indexes().to_list(length=None)
                for idx in indexes:
                    print(f"    - {idx['name']}: {idx['key']}")
                
                # Show sample document
                print("\n  Sample Document:")
                print(json.dumps(sample_docs[0], indent=4, default=str))
            else:
                print("  No documents found in collection")
        
        # 5. Additional analysis
        print("\n5. COLLECTION DETAILS:")
        print("-" * 40)
        
        # Get all collections across all databases
        all_collections = {}
        for db_name in user_databases:
            db = client[db_name]
            collections = await db.list_collection_names()
            all_collections[db_name] = collections
        
        print("All collections by database:")
        for db_name, collections in all_collections.items():
            if collections:  # Only show databases with collections
                print(f"\n  {db_name}:")
                for coll in sorted(collections):
                    print(f"    - {coll}")
        
        print("\n" + "=" * 80)
        print("Onestep cluster analysis complete!")
        
    except Exception as e:
        print(f"Error analyzing Onestep MongoDB structure: {e}")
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
    asyncio.run(analyze_onestep_structure())