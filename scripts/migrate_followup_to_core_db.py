"""
MongoDB Migration Script - Followup System to Core_db
Migrates users and customer_profiles from Client_db to Core_db
Creates followup_events collection with proper schema and indexes
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
from typing import Dict, List, Any
import logging
from bson import ObjectId

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MongoDB connection
MONGODB_URI = "mongodb+srv://naveen:1mFGyIaQNk59ATlj@customer-connect.cmdnf3p.mongodb.net/?retryWrites=true&w=majority&appName=customer-connect&tls=true&tlsAllowInvalidCertificates=true"


async def create_followup_events_collection(db):
    """Create followup_events collection with proper indexes"""
    try:
        # Create collection if it doesn't exist
        collections = await db.list_collection_names()
        if 'followup_events' not in collections:
            await db.create_collection('followup_events')
            logger.info("Created followup_events collection")
        else:
            logger.info("followup_events collection already exists")
        
        # Get collection
        collection = db['followup_events']
        
        # Create indexes
        indexes = [
            ("event_id", 1),  # Single field index
            ("user_phone", 1),
            ("event_type", 1),
            ("status", 1),
            ("next_message_due", 1),
            ([("user_phone", 1), ("event_type", 1)], None),  # Compound indexes
            ([("status", 1), ("next_message_due", 1)], None),
            ([("created_at", -1)], None),
            ([("user_phone", 1), ("status", 1)], None)
        ]
        
        for index in indexes:
            try:
                if isinstance(index[0], list):
                    # Compound index
                    await collection.create_index(index[0])
                    logger.info(f"Created compound index: {index[0]}")
                else:
                    # Single field index
                    await collection.create_index([(index[0], index[1])])
                    logger.info(f"Created index on: {index[0]}")
            except Exception as e:
                logger.warning(f"Index already exists or error creating: {e}")
        
        # Create unique index on event_id
        try:
            await collection.create_index([("event_id", 1)], unique=True)
            logger.info("Created unique index on event_id")
        except Exception as e:
            logger.warning(f"Unique index on event_id already exists or error: {e}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error creating followup_events collection: {e}")
        return False


async def migrate_users_to_customers(client_db, core_db):
    """Migrate users from Client_db to Core_db as customers collection"""
    try:
        # Get source and destination collections
        source_collection = client_db['users']
        
        # Create customers collection if it doesn't exist
        collections = await core_db.list_collection_names()
        if 'customers' not in collections:
            await core_db.create_collection('customers')
            logger.info("Created customers collection in Core_db")
        
        dest_collection = core_db['customers']
        
        # Get all users from Client_db
        users = await source_collection.find({}).to_list(length=None)
        logger.info(f"Found {len(users)} users to migrate")
        
        if not users:
            logger.info("No users to migrate")
            return 0
        
        # Prepare documents for insertion
        customers = []
        for user in users:
            # Create new customer document
            customer = {
                "_id": ObjectId(),  # Generate new ObjectId
                "phone_number": user.get("phone_number"),
                "email": user.get("email"),
                "name": user.get("name"),
                "personal_info": user.get("personal_info", {}),
                "is_active": user.get("is_active", True),
                "whatsapp_opt_in": user.get("whatsapp_opt_in", True),
                "last_active": user.get("last_active"),
                "created_at": user.get("created_at", datetime.now(timezone.utc))
            }
            customers.append(customer)
        
        # Delete existing customers to avoid duplicates (optional - remove if you want to keep existing)
        existing_count = await dest_collection.count_documents({})
        if existing_count > 0:
            logger.info(f"Found {existing_count} existing customers. Clearing before migration...")
            await dest_collection.delete_many({})
        
        # Insert customers
        result = await dest_collection.insert_many(customers)
        logger.info(f"Successfully migrated {len(result.inserted_ids)} users to customers collection")
        
        # Create indexes on customers collection
        await dest_collection.create_index([("phone_number", 1)], unique=True)
        await dest_collection.create_index([("email", 1)])
        await dest_collection.create_index([("whatsapp_opt_in", 1)])
        await dest_collection.create_index([("created_at", -1)])
        logger.info("Created indexes on customers collection")
        
        return len(result.inserted_ids)
        
    except Exception as e:
        logger.error(f"Error migrating users to customers: {e}")
        raise


async def migrate_customer_profiles(client_db, core_db):
    """Migrate customer_profiles from Client_db to Core_db"""
    try:
        # Get source and destination collections
        source_collection = client_db['customer_profiles']
        
        # Create customer_profiles collection if it doesn't exist
        collections = await core_db.list_collection_names()
        if 'customer_profiles' not in collections:
            await core_db.create_collection('customer_profiles')
            logger.info("Created customer_profiles collection in Core_db")
        
        dest_collection = core_db['customer_profiles']
        
        # Get all customer profiles from Client_db
        profiles = await source_collection.find({}).to_list(length=None)
        logger.info(f"Found {len(profiles)} customer profiles to migrate")
        
        if not profiles:
            logger.info("No customer profiles to migrate")
            return 0
        
        # Prepare documents for insertion
        migrated_profiles = []
        for profile in profiles:
            # Create new profile document
            migrated_profile = profile.copy()
            migrated_profile["_id"] = ObjectId()  # Generate new ObjectId
            migrated_profiles.append(migrated_profile)
        
        # Delete existing profiles to avoid duplicates
        existing_count = await dest_collection.count_documents({})
        if existing_count > 0:
            logger.info(f"Found {existing_count} existing customer profiles. Clearing before migration...")
            await dest_collection.delete_many({})
        
        # Insert profiles
        result = await dest_collection.insert_many(migrated_profiles)
        logger.info(f"Successfully migrated {len(result.inserted_ids)} customer profiles")
        
        # Create indexes on customer_profiles collection
        await dest_collection.create_index([("phone_number", 1)], unique=True)
        await dest_collection.create_index([("user_name", 1)])
        await dest_collection.create_index([("segments", 1)])
        await dest_collection.create_index([("loyalty_score", -1)])
        await dest_collection.create_index([("created_at", -1)])
        logger.info("Created indexes on customer_profiles collection")
        
        return len(result.inserted_ids)
        
    except Exception as e:
        logger.error(f"Error migrating customer profiles: {e}")
        raise


async def verify_migration(core_db):
    """Verify the migration was successful"""
    try:
        logger.info("\n" + "="*50)
        logger.info("MIGRATION VERIFICATION")
        logger.info("="*50)
        
        # Check followup_events collection
        followup_collection = core_db['followup_events']
        followup_count = await followup_collection.count_documents({})
        indexes = await followup_collection.list_indexes().to_list(length=None)
        
        logger.info(f"\nfollowup_events collection:")
        logger.info(f"  - Document count: {followup_count}")
        logger.info(f"  - Indexes: {len(indexes)}")
        for idx in indexes:
            logger.info(f"    - {idx['name']}: {idx['key']}")
        
        # Check customers collection
        customers_collection = core_db['customers']
        customers_count = await customers_collection.count_documents({})
        customer_indexes = await customers_collection.list_indexes().to_list(length=None)
        
        logger.info(f"\ncustomers collection:")
        logger.info(f"  - Document count: {customers_count}")
        logger.info(f"  - Indexes: {len(customer_indexes)}")
        
        # Sample customer document
        sample_customer = await customers_collection.find_one({})
        if sample_customer:
            logger.info(f"  - Sample customer fields: {list(sample_customer.keys())}")
        
        # Check customer_profiles collection
        profiles_collection = core_db['customer_profiles']
        profiles_count = await profiles_collection.count_documents({})
        profile_indexes = await profiles_collection.list_indexes().to_list(length=None)
        
        logger.info(f"\ncustomer_profiles collection:")
        logger.info(f"  - Document count: {profiles_count}")
        logger.info(f"  - Indexes: {len(profile_indexes)}")
        
        # Sample profile document
        sample_profile = await profiles_collection.find_one({})
        if sample_profile:
            logger.info(f"  - Sample profile fields: {list(sample_profile.keys())}")
        
        logger.info("\n" + "="*50)
        logger.info("Migration verification complete!")
        
    except Exception as e:
        logger.error(f"Error during verification: {e}")


async def main():
    """Main migration function"""
    client = AsyncIOMotorClient(MONGODB_URI)
    
    try:
        logger.info("Starting MongoDB migration...")
        logger.info(f"Connected to: {MONGODB_URI.split('@')[1].split('?')[0]}")
        
        # Get databases
        client_db = client['Client_db']
        core_db = client['Core_db']
        
        # Step 1: Create followup_events collection
        logger.info("\nStep 1: Creating followup_events collection...")
        await create_followup_events_collection(core_db)
        
        # Step 2: Migrate users to customers
        logger.info("\nStep 2: Migrating users to customers...")
        users_migrated = await migrate_users_to_customers(client_db, core_db)
        
        # Step 3: Migrate customer_profiles
        logger.info("\nStep 3: Migrating customer_profiles...")
        profiles_migrated = await migrate_customer_profiles(client_db, core_db)
        
        # Step 4: Verify migration
        logger.info("\nStep 4: Verifying migration...")
        await verify_migration(core_db)
        
        logger.info("\n" + "="*50)
        logger.info("MIGRATION SUMMARY")
        logger.info("="*50)
        logger.info(f"✓ Created followup_events collection with indexes")
        logger.info(f"✓ Migrated {users_migrated} users to customers collection")
        logger.info(f"✓ Migrated {profiles_migrated} customer profiles")
        logger.info("\nMigration completed successfully!")
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise
    
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())