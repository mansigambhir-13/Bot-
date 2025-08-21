"""
Remove migration fields from MongoDB collections - Automatic version
Cleans up temporary migration metadata from customers and customer_profiles collections
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MongoDB connection
MONGODB_URI = "mongodb+srv://naveen:1mFGyIaQNk59ATlj@customer-connect.cmdnf3p.mongodb.net/?retryWrites=true&w=majority&appName=customer-connect&tls=true&tlsAllowInvalidCertificates=true"


async def remove_migration_fields():
    """Remove migration-related fields from Core_db collections"""
    
    client = AsyncIOMotorClient(MONGODB_URI)
    
    try:
        logger.info("Starting migration fields cleanup...")
        logger.info("=" * 60)
        
        # Get Core_db
        db = client['Core_db']
        
        # 1. Clean customers collection
        logger.info("\n1. Cleaning customers collection...")
        customers_coll = db['customers']
        
        # Count documents before cleanup
        customers_count = await customers_coll.count_documents({})
        logger.info(f"Total documents in customers: {customers_count}")
        
        # Count documents with migration fields
        migration_count = await customers_coll.count_documents({
            "$or": [
                {"migrated_from_client_db": {"$exists": True}},
                {"migration_date": {"$exists": True}},
                {"original_user_id": {"$exists": True}}
            ]
        })
        logger.info(f"Documents with migration fields: {migration_count}")
        
        if migration_count > 0:
            # Remove migration fields
            result = await customers_coll.update_many(
                {},
                {
                    "$unset": {
                        "migrated_from_client_db": "",
                        "migration_date": "",
                        "original_user_id": ""
                    }
                }
            )
            logger.info(f"Updated {result.modified_count} customer documents")
        else:
            logger.info("No migration fields found in customers collection")
        
        # 2. Clean customer_profiles collection
        logger.info("\n2. Cleaning customer_profiles collection...")
        profiles_coll = db['customer_profiles']
        
        # Count documents before cleanup
        profiles_count = await profiles_coll.count_documents({})
        logger.info(f"Total documents in customer_profiles: {profiles_count}")
        
        # Count documents with migration fields
        migration_count = await profiles_coll.count_documents({
            "$or": [
                {"migrated_from_client_db": {"$exists": True}},
                {"migration_date": {"$exists": True}},
                {"original_profile_id": {"$exists": True}}
            ]
        })
        logger.info(f"Documents with migration fields: {migration_count}")
        
        if migration_count > 0:
            # Remove migration fields
            result = await profiles_coll.update_many(
                {},
                {
                    "$unset": {
                        "migrated_from_client_db": "",
                        "migration_date": "",
                        "original_profile_id": ""
                    }
                }
            )
            logger.info(f"Updated {result.modified_count} customer profile documents")
        else:
            logger.info("No migration fields found in customer_profiles collection")
        
        # 3. Verify cleanup
        logger.info("\n3. Verifying cleanup...")
        
        # Check customers collection
        remaining_customers = await customers_coll.count_documents({
            "$or": [
                {"migrated_from_client_db": {"$exists": True}},
                {"migration_date": {"$exists": True}},
                {"original_user_id": {"$exists": True}}
            ]
        })
        
        # Check customer_profiles collection
        remaining_profiles = await profiles_coll.count_documents({
            "$or": [
                {"migrated_from_client_db": {"$exists": True}},
                {"migration_date": {"$exists": True}},
                {"original_profile_id": {"$exists": True}}
            ]
        })
        
        logger.info(f"Remaining migration fields in customers: {remaining_customers}")
        logger.info(f"Remaining migration fields in customer_profiles: {remaining_profiles}")
        
        # Sample a cleaned document from each collection
        logger.info("\n4. Sample cleaned documents:")
        
        sample_customer = await customers_coll.find_one({})
        if sample_customer:
            logger.info(f"\nSample customer fields: {list(sample_customer.keys())}")
        
        sample_profile = await profiles_coll.find_one({})
        if sample_profile:
            logger.info(f"\nSample profile fields: {list(sample_profile.keys())}")
        
        logger.info("\n" + "=" * 60)
        logger.info("Migration fields cleanup completed successfully!")
        
        if remaining_customers == 0 and remaining_profiles == 0:
            logger.info("✓ All migration fields have been removed")
        else:
            logger.warning("⚠ Some migration fields may still remain")
        
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
        raise
    
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(remove_migration_fields())