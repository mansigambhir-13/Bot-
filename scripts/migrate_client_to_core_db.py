"""
Migrate Data from Client_db to Core_db
Copies users and customer_profiles collections from Client_db to Core_db
Maps: users -> customer, customer_profiles -> customer_profiles
"""
import asyncio
import os
import sys
from datetime import datetime, timezone
from typing import Dict, Any, List
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie, Document
from pydantic import Field
from pymongo import ASCENDING, DESCENDING
import logging

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MongoDB connection string
MONGODB_URI = "mongodb+srv://naveen:1mFGyIaQNk59ATlj@customer-connect.cmdnf3p.mongodb.net/?retryWrites=true&w=majority&appName=customer-connect"
CLIENT_DB_NAME = "Client_db"
CORE_DB_NAME = "Core_db"


# Source schemas (Client_db)
class SourceUser(Document):
    """User schema from Client_db"""
    phone_number: str = Field(..., description="Unique phone number")
    email: str = Field(..., description="Email address")
    name: str = Field(..., description="User's full name")
    personal_info: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = Field(default=True)
    whatsapp_opt_in: bool = Field(default=True)
    last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "users"


class SourceCustomerProfile(Document):
    """Customer Profile schema from Client_db"""
    phone_number: str = Field(..., description="Reference to user phone number")
    user_name: str = Field(..., description="User's name for reference")
    segments: List[str] = Field(default_factory=list)
    loyalty_score: float = Field(default=0.0)
    average_order_value: float = Field(default=0.0)
    total_orders: int = Field(default=0)
    total_spent: float = Field(default=0.0)
    style_preferences: Dict[str, Any] = Field(default_factory=dict)
    buying_patterns: Dict[str, Any] = Field(default_factory=dict)
    ai_insights: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "customer_profiles"


# Destination schemas (Core_db)
class DestinationCustomer(Document):
    """Customer schema for Core_db (renamed from User)"""
    phone_number: str = Field(..., description="Unique phone number")
    email: str = Field(..., description="Email address")
    name: str = Field(..., description="User's full name")
    personal_info: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = Field(default=True)
    whatsapp_opt_in: bool = Field(default=True)
    last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "customer"  # Renamed collection


class DestinationCustomerProfile(Document):
    """Customer Profile schema for Core_db"""
    phone_number: str = Field(..., description="Reference to customer phone number")
    user_name: str = Field(..., description="Customer's name for reference")
    segments: List[str] = Field(default_factory=list)
    loyalty_score: float = Field(default=0.0)
    average_order_value: float = Field(default=0.0)
    total_orders: int = Field(default=0)
    total_spent: float = Field(default=0.0)
    style_preferences: Dict[str, Any] = Field(default_factory=dict)
    buying_patterns: Dict[str, Any] = Field(default_factory=dict)
    ai_insights: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "customer_profiles"  # Same collection name


async def migrate_data():
    """Migrate data from Client_db to Core_db"""
    
    try:
        # Connect to MongoDB
        client = AsyncIOMotorClient(MONGODB_URI)
        
        # Initialize source database (Client_db)
        logger.info(f"Connecting to source database: {CLIENT_DB_NAME}")
        await init_beanie(
            database=client[CLIENT_DB_NAME],
            document_models=[SourceUser, SourceCustomerProfile]
        )
        
        # Get source data
        logger.info("Fetching source data...")
        source_users = await SourceUser.find_all().to_list()
        source_profiles = await SourceCustomerProfile.find_all().to_list()
        
        logger.info(f"Found {len(source_users)} users and {len(source_profiles)} profiles in {CLIENT_DB_NAME}")
        
        if len(source_users) == 0 and len(source_profiles) == 0:
            logger.warning("No data found in Client_db to migrate!")
            client.close()
            return
        
        # Initialize destination database (Core_db)
        logger.info(f"Connecting to destination database: {CORE_DB_NAME}")
        await init_beanie(
            database=client[CORE_DB_NAME],
            document_models=[DestinationCustomer, DestinationCustomerProfile]
        )
        
        # Check if destination already has data
        existing_customers = await DestinationCustomer.count()
        existing_profiles = await DestinationCustomerProfile.count()
        
        if existing_customers > 0 or existing_profiles > 0:
            logger.warning(f"Destination database already has data: {existing_customers} customers, {existing_profiles} profiles")
            user_input = input("Clear existing data and proceed with migration? (y/N): ")
            if user_input.lower() != 'y':
                logger.info("Migration cancelled.")
                client.close()
                return
            
            # Clear existing data
            await DestinationCustomer.delete_all()
            await DestinationCustomerProfile.delete_all()
            logger.info("Cleared existing data in Core_db")
        
        # Migrate users to customers
        logger.info("Migrating users to customers...")
        migrated_customers = 0
        
        for source_user in source_users:
            try:
                # Convert source user to destination customer
                customer_data = {
                    "phone_number": source_user.phone_number,
                    "email": source_user.email,
                    "name": source_user.name,
                    "personal_info": source_user.personal_info or {},
                    "is_active": source_user.is_active,
                    "whatsapp_opt_in": source_user.whatsapp_opt_in,
                    "last_active": source_user.last_active,
                    "created_at": source_user.created_at
                }
                
                destination_customer = DestinationCustomer(**customer_data)
                await destination_customer.insert()
                migrated_customers += 1
                
                logger.info(f"Migrated customer: {source_user.name} ({source_user.phone_number})")
                
            except Exception as e:
                logger.error(f"Error migrating user {source_user.phone_number}: {e}")
        
        # Migrate customer profiles
        logger.info("Migrating customer profiles...")
        migrated_profiles = 0
        
        for source_profile in source_profiles:
            try:
                # Convert source profile to destination profile
                profile_data = {
                    "phone_number": source_profile.phone_number,
                    "user_name": source_profile.user_name,
                    "segments": source_profile.segments or [],
                    "loyalty_score": source_profile.loyalty_score,
                    "average_order_value": source_profile.average_order_value,
                    "total_orders": source_profile.total_orders,
                    "total_spent": source_profile.total_spent,
                    "style_preferences": source_profile.style_preferences or {},
                    "buying_patterns": source_profile.buying_patterns or {},
                    "ai_insights": source_profile.ai_insights or {},
                    "created_at": source_profile.created_at,
                    "updated_at": source_profile.updated_at
                }
                
                destination_profile = DestinationCustomerProfile(**profile_data)
                await destination_profile.insert()
                migrated_profiles += 1
                
                logger.info(f"Migrated profile for: {source_profile.user_name} ({source_profile.phone_number})")
                
            except Exception as e:
                logger.error(f"Error migrating profile {source_profile.phone_number}: {e}")
        
        # Verify migration
        final_customers = await DestinationCustomer.count()
        final_profiles = await DestinationCustomerProfile.count()
        
        logger.info(f"\nMigration completed!")
        logger.info(f"Source ({CLIENT_DB_NAME}): {len(source_users)} users, {len(source_profiles)} profiles")
        logger.info(f"Destination ({CORE_DB_NAME}): {final_customers} customers, {final_profiles} profiles")
        logger.info(f"Successfully migrated: {migrated_customers} customers, {migrated_profiles} profiles")
        
        # Perform data integrity checks
        logger.info("\nPerforming data integrity checks...")
        
        # Check for any customers without profiles
        customers_without_profiles = []
        for customer in await DestinationCustomer.find_all().to_list():
            profile = await DestinationCustomerProfile.find_one(
                DestinationCustomerProfile.phone_number == customer.phone_number
            )
            if not profile:
                customers_without_profiles.append(customer.phone_number)
        
        if customers_without_profiles:
            logger.warning(f"Customers without profiles: {customers_without_profiles}")
        else:
            logger.info("✓ All customers have corresponding profiles")
        
        # Check for orphaned profiles
        orphaned_profiles = []
        for profile in await DestinationCustomerProfile.find_all().to_list():
            customer = await DestinationCustomer.find_one(
                DestinationCustomer.phone_number == profile.phone_number
            )
            if not customer:
                orphaned_profiles.append(profile.phone_number)
        
        if orphaned_profiles:
            logger.warning(f"Orphaned profiles: {orphaned_profiles}")
        else:
            logger.info("✓ All profiles have corresponding customers")
        
        # Display sample data
        logger.info("\nSample migrated data:")
        sample_customer = await DestinationCustomer.find_one()
        if sample_customer:
            sample_profile = await DestinationCustomerProfile.find_one(
                DestinationCustomerProfile.phone_number == sample_customer.phone_number
            )
            
            logger.info(f"Customer: {sample_customer.name}")
            logger.info(f"Phone: {sample_customer.phone_number}")
            logger.info(f"Email: {sample_customer.email}")
            if sample_profile:
                logger.info(f"Loyalty Score: {sample_profile.loyalty_score}")
                logger.info(f"AOV: ₹{sample_profile.average_order_value}")
                logger.info(f"Segments: {', '.join(sample_profile.segments)}")
        
        logger.info(f"\nCollection mapping:")
        logger.info(f"- {CLIENT_DB_NAME}.users → {CORE_DB_NAME}.customer")
        logger.info(f"- {CLIENT_DB_NAME}.customer_profiles → {CORE_DB_NAME}.customer_profiles")
        
        # Close connection
        client.close()
        
    except Exception as e:
        logger.error(f"Error during migration: {e}")
        raise


async def verify_migration():
    """Verify the migration was successful"""
    
    try:
        client = AsyncIOMotorClient(MONGODB_URI)
        
        # Check source database
        await init_beanie(
            database=client[CLIENT_DB_NAME],
            document_models=[SourceUser, SourceCustomerProfile]
        )
        
        source_users_count = await SourceUser.count()
        source_profiles_count = await SourceCustomerProfile.count()
        
        # Check destination database
        await init_beanie(
            database=client[CORE_DB_NAME],
            document_models=[DestinationCustomer, DestinationCustomerProfile]
        )
        
        dest_customers_count = await DestinationCustomer.count()
        dest_profiles_count = await DestinationCustomerProfile.count()
        
        logger.info("\nMigration Verification:")
        logger.info(f"Source ({CLIENT_DB_NAME}):")
        logger.info(f"  - users: {source_users_count}")
        logger.info(f"  - customer_profiles: {source_profiles_count}")
        
        logger.info(f"Destination ({CORE_DB_NAME}):")
        logger.info(f"  - customer: {dest_customers_count}")
        logger.info(f"  - customer_profiles: {dest_profiles_count}")
        
        # Check if counts match
        if source_users_count == dest_customers_count and source_profiles_count == dest_profiles_count:
            logger.info("✓ Migration verification successful - counts match!")
        else:
            logger.warning("⚠ Migration verification failed - counts don't match!")
        
        client.close()
        
    except Exception as e:
        logger.error(f"Error during verification: {e}")


async def main():
    """Main function"""
    logger.info("MongoDB Data Migration: Client_db → Core_db")
    logger.info(f"Source: {CLIENT_DB_NAME} (users, customer_profiles)")
    logger.info(f"Destination: {CORE_DB_NAME} (customer, customer_profiles)")
    logger.info("=" * 60)
    
    import argparse
    parser = argparse.ArgumentParser(description='Migrate data from Client_db to Core_db')
    parser.add_argument('--verify', action='store_true', help='Only verify migration (no data transfer)')
    
    args = parser.parse_args()
    
    if args.verify:
        await verify_migration()
    else:
        await migrate_data()


if __name__ == "__main__":
    asyncio.run(main())