"""
Verify Core_db Migration - Data Integrity Check
Compares data between Client_db and Core_db to ensure successful migration
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
import json
from typing import Dict, List, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MongoDB connection
MONGODB_URI = "mongodb+srv://naveen:1mFGyIaQNk59ATlj@customer-connect.cmdnf3p.mongodb.net/?retryWrites=true&w=majority&appName=customer-connect&tls=true&tlsAllowInvalidCertificates=true"


async def compare_user_data(client_db, core_db):
    """Compare users in Client_db with customers in Core_db"""
    logger.info("\n" + "="*50)
    logger.info("COMPARING USER DATA")
    logger.info("="*50)
    
    # Get collections
    users_coll = client_db['users']
    customers_coll = core_db['customers']
    
    # Get all users and customers
    users = await users_coll.find({}).to_list(length=None)
    customers = await customers_coll.find({}).to_list(length=None)
    
    logger.info(f"Client_db.users count: {len(users)}")
    logger.info(f"Core_db.customers count: {len(customers)}")
    
    # Create phone number maps
    user_map = {user['phone_number']: user for user in users}
    customer_map = {customer['phone_number']: customer for customer in customers}
    
    # Check if all users were migrated
    missing_customers = []
    matched_customers = []
    
    for phone, user in user_map.items():
        if phone in customer_map:
            matched_customers.append(phone)
            customer = customer_map[phone]
            
            # Verify key fields match
            fields_match = True
            for field in ['email', 'name', 'is_active', 'whatsapp_opt_in']:
                if user.get(field) != customer.get(field):
                    logger.warning(f"Field mismatch for {phone}: {field} - User: {user.get(field)}, Customer: {customer.get(field)}")
                    fields_match = False
            
            if fields_match:
                logger.info(f"✓ {phone} - All fields match")
        else:
            missing_customers.append(phone)
            logger.error(f"✗ {phone} - Missing in customers collection")
    
    logger.info(f"\nMatched: {len(matched_customers)}/{len(users)}")
    if missing_customers:
        logger.error(f"Missing customers: {missing_customers}")
    
    return len(matched_customers) == len(users)


async def compare_profile_data(client_db, core_db):
    """Compare customer_profiles between Client_db and Core_db"""
    logger.info("\n" + "="*50)
    logger.info("COMPARING CUSTOMER PROFILE DATA")
    logger.info("="*50)
    
    # Get collections
    profiles_client = client_db['customer_profiles']
    profiles_core = core_db['customer_profiles']
    
    # Get all profiles
    client_profiles = await profiles_client.find({}).to_list(length=None)
    core_profiles = await profiles_core.find({}).to_list(length=None)
    
    logger.info(f"Client_db.customer_profiles count: {len(client_profiles)}")
    logger.info(f"Core_db.customer_profiles count: {len(core_profiles)}")
    
    # Create phone number maps
    client_map = {p['phone_number']: p for p in client_profiles}
    core_map = {p['phone_number']: p for p in core_profiles}
    
    # Check if all profiles were migrated
    missing_profiles = []
    matched_profiles = []
    
    for phone, client_profile in client_map.items():
        if phone in core_map:
            matched_profiles.append(phone)
            core_profile = core_map[phone]
            
            # Verify key fields match
            fields_to_check = [
                'user_name', 'segments', 'loyalty_score', 
                'average_order_value', 'total_orders', 'total_spent'
            ]
            
            fields_match = True
            for field in fields_to_check:
                if client_profile.get(field) != core_profile.get(field):
                    logger.warning(f"Field mismatch for {phone}: {field}")
                    fields_match = False
            
            # Check nested objects
            if client_profile.get('style_preferences') != core_profile.get('style_preferences'):
                logger.warning(f"Style preferences mismatch for {phone}")
                fields_match = False
            
            if fields_match:
                logger.info(f"✓ {phone} - All fields match")
        else:
            missing_profiles.append(phone)
            logger.error(f"✗ {phone} - Missing in Core_db")
    
    logger.info(f"\nMatched: {len(matched_profiles)}/{len(client_profiles)}")
    if missing_profiles:
        logger.error(f"Missing profiles: {missing_profiles}")
    
    return len(matched_profiles) == len(client_profiles)


async def verify_followup_collection(core_db):
    """Verify followup_events collection setup"""
    logger.info("\n" + "="*50)
    logger.info("VERIFYING FOLLOWUP_EVENTS COLLECTION")
    logger.info("="*50)
    
    collection = core_db['followup_events']
    
    # Check indexes
    indexes = await collection.list_indexes().to_list(length=None)
    logger.info(f"Total indexes: {len(indexes)}")
    
    required_indexes = [
        'event_id_1',
        'user_phone_1',
        'event_type_1',
        'status_1',
        'next_message_due_1',
        'user_phone_1_event_type_1',
        'status_1_next_message_due_1',
        'created_at_-1',
        'user_phone_1_status_1'
    ]
    
    existing_index_names = [idx['name'] for idx in indexes]
    
    for req_idx in required_indexes:
        if req_idx in existing_index_names:
            logger.info(f"✓ Index exists: {req_idx}")
        else:
            logger.error(f"✗ Missing index: {req_idx}")
    
    # Test inserting a sample followup event
    try:
        sample_event = {
            "event_id": "test_" + str(datetime.now().timestamp()),
            "user_phone": "+919876543210",
            "event_type": "test_event",
            "event_data": {"test": True},
            "event_timestamp": datetime.utcnow(),
            "followup_config": {"schedule": []},
            "status": "test",
            "messages_sent": [],
            "created_at": datetime.utcnow(),
            "last_updated": datetime.utcnow()
        }
        
        result = await collection.insert_one(sample_event)
        logger.info(f"✓ Test insert successful: {result.inserted_id}")
        
        # Clean up test document
        await collection.delete_one({"_id": result.inserted_id})
        logger.info("✓ Test document cleaned up")
        
        return True
    except Exception as e:
        logger.error(f"✗ Test insert failed: {e}")
        return False


async def display_sample_data(core_db):
    """Display sample data from migrated collections"""
    logger.info("\n" + "="*50)
    logger.info("SAMPLE DATA FROM CORE_DB")
    logger.info("="*50)
    
    # Sample customer
    customers_coll = core_db['customers']
    sample_customer = await customers_coll.find_one({})
    if sample_customer:
        logger.info("\nSample Customer:")
        logger.info(json.dumps({
            "phone_number": sample_customer.get("phone_number"),
            "name": sample_customer.get("name"),
            "email": sample_customer.get("email"),
            "whatsapp_opt_in": sample_customer.get("whatsapp_opt_in")
        }, indent=2))
    
    # Sample profile
    profiles_coll = core_db['customer_profiles']
    sample_profile = await profiles_coll.find_one({})
    if sample_profile:
        logger.info("\nSample Customer Profile:")
        logger.info(json.dumps({
            "phone_number": sample_profile.get("phone_number"),
            "user_name": sample_profile.get("user_name"),
            "loyalty_score": sample_profile.get("loyalty_score"),
            "segments": sample_profile.get("segments")
        }, indent=2))


async def main():
    """Main verification function"""
    client = AsyncIOMotorClient(MONGODB_URI)
    
    try:
        logger.info("Starting migration verification...")
        logger.info(f"Connected to: {MONGODB_URI.split('@')[1].split('?')[0]}")
        
        # Get databases
        client_db = client['Client_db']
        core_db = client['Core_db']
        
        # Run verifications
        users_ok = await compare_user_data(client_db, core_db)
        profiles_ok = await compare_profile_data(client_db, core_db)
        followup_ok = await verify_followup_collection(core_db)
        
        # Display sample data
        await display_sample_data(core_db)
        
        # Summary
        logger.info("\n" + "="*50)
        logger.info("VERIFICATION SUMMARY")
        logger.info("="*50)
        logger.info(f"Users migration: {'✓ PASSED' if users_ok else '✗ FAILED'}")
        logger.info(f"Profiles migration: {'✓ PASSED' if profiles_ok else '✗ FAILED'}")
        logger.info(f"Followup collection: {'✓ PASSED' if followup_ok else '✗ FAILED'}")
        
        if users_ok and profiles_ok and followup_ok:
            logger.info("\n✓ All verifications PASSED! Migration successful.")
        else:
            logger.error("\n✗ Some verifications FAILED. Please check the logs.")
        
    except Exception as e:
        logger.error(f"Verification failed: {e}")
        raise
    
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())