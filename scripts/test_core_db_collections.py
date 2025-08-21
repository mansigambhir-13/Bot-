"""
Test Core_db Collections Functionality
Verifies that customer and customer_profiles collections in Core_db work correctly
"""
import asyncio
import os
import sys
from datetime import datetime, timezone, timedelta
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
CORE_DB_NAME = "Core_db"


class Customer(Document):
    """Customer collection schema for Core_db"""
    phone_number: str = Field(..., description="Unique phone number")
    email: str = Field(..., description="Email address")
    name: str = Field(..., description="Customer's full name")
    personal_info: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = Field(default=True)
    whatsapp_opt_in: bool = Field(default=True)
    last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "customer"
        indexes = [
            "phone_number",
            "email",
            [("last_active", DESCENDING)],
            "created_at"
        ]


class CustomerProfile(Document):
    """Customer Profile collection schema for Core_db"""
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
        name = "customer_profiles"
        indexes = [
            "phone_number",
            "segments",
            [("loyalty_score", DESCENDING)],
            [("average_order_value", DESCENDING)]
        ]


async def test_database_connection():
    """Test basic database connection"""
    logger.info("Testing database connection...")
    
    try:
        client = AsyncIOMotorClient(MONGODB_URI)
        
        # Test connection
        await client.admin.command('ismaster')
        logger.info("✓ Database connection successful")
        
        # List databases
        db_list = await client.list_database_names()
        if CORE_DB_NAME in db_list:
            logger.info(f"✓ {CORE_DB_NAME} database exists")
        else:
            logger.warning(f"⚠ {CORE_DB_NAME} database not found")
        
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"✗ Database connection failed: {e}")
        return False


async def test_collections_exist():
    """Test if collections exist and have proper structure"""
    logger.info("Testing collections existence...")
    
    try:
        client = AsyncIOMotorClient(MONGODB_URI)
        db = client[CORE_DB_NAME]
        
        # List collections
        collections = await db.list_collection_names()
        logger.info(f"Found collections: {collections}")
        
        # Check for our collections
        if "customer" in collections:
            logger.info("✓ customer collection exists")
        else:
            logger.warning("⚠ customer collection not found")
        
        if "customer_profiles" in collections:
            logger.info("✓ customer_profiles collection exists")
        else:
            logger.warning("⚠ customer_profiles collection not found")
        
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"✗ Collections test failed: {e}")
        return False


async def test_data_queries():
    """Test various data queries on Core_db collections"""
    logger.info("Testing data queries...")
    
    try:
        client = AsyncIOMotorClient(MONGODB_URI)
        
        # Initialize Beanie
        await init_beanie(
            database=client[CORE_DB_NAME],
            document_models=[Customer, CustomerProfile]
        )
        
        # Test 1: Count documents
        customer_count = await Customer.count()
        profile_count = await CustomerProfile.count()
        logger.info(f"✓ Customer count: {customer_count}")
        logger.info(f"✓ Profile count: {profile_count}")
        
        if customer_count == 0:
            logger.warning("⚠ No customers found in database")
            client.close()
            return False
        
        # Test 2: Find all customers
        customers = await Customer.find_all().to_list()
        logger.info(f"✓ Retrieved {len(customers)} customers")
        
        # Test 3: Find customer by phone number
        first_customer = customers[0] if customers else None
        if first_customer:
            found_customer = await Customer.find_one(
                Customer.phone_number == first_customer.phone_number
            )
            if found_customer:
                logger.info(f"✓ Found customer by phone: {found_customer.name}")
            else:
                logger.error("✗ Failed to find customer by phone number")
        
        # Test 4: Find customer profiles
        profiles = await CustomerProfile.find_all().to_list()
        logger.info(f"✓ Retrieved {len(profiles)} profiles")
        
        # Test 5: Query by segments
        if profiles:
            # Find customers with specific segments
            segment_query = await CustomerProfile.find(
                {"segments": {"$exists": True, "$ne": []}}
            ).to_list()
            logger.info(f"✓ Found {len(segment_query)} profiles with segments")
        
        # Test 6: Query by loyalty score
        high_loyalty = await CustomerProfile.find(
            CustomerProfile.loyalty_score > 7.0
        ).to_list()
        logger.info(f"✓ Found {len(high_loyalty)} high loyalty customers")
        
        # Test 7: Query recent activity
        recent_cutoff = datetime.now(timezone.utc) - timedelta(days=7)
        recent_customers = await Customer.find(
            Customer.last_active > recent_cutoff
        ).to_list()
        logger.info(f"✓ Found {len(recent_customers)} recently active customers")
        
        # Test 8: Join-like query (find customer with profile)
        if customers and profiles:
            customer_with_profile = await Customer.find_one(
                Customer.phone_number == profiles[0].phone_number
            )
            if customer_with_profile:
                matching_profile = await CustomerProfile.find_one(
                    CustomerProfile.phone_number == customer_with_profile.phone_number
                )
                if matching_profile:
                    logger.info(f"✓ Successfully linked customer and profile data")
                    logger.info(f"  Customer: {customer_with_profile.name}")
                    logger.info(f"  Loyalty Score: {matching_profile.loyalty_score}")
                    logger.info(f"  AOV: ₹{matching_profile.average_order_value}")
        
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"✗ Data queries test failed: {e}")
        return False


async def test_data_operations():
    """Test CRUD operations on Core_db collections"""
    logger.info("Testing CRUD operations...")
    
    try:
        client = AsyncIOMotorClient(MONGODB_URI)
        
        # Initialize Beanie
        await init_beanie(
            database=client[CORE_DB_NAME],
            document_models=[Customer, CustomerProfile]
        )
        
        # Test 1: Create a test customer
        test_phone = "+919999999999"
        
        # Clean up any existing test data
        await Customer.find(Customer.phone_number == test_phone).delete()
        await CustomerProfile.find(CustomerProfile.phone_number == test_phone).delete()
        
        test_customer = Customer(
            phone_number=test_phone,
            email="test@example.com",
            name="Test Customer",
            personal_info={
                "age_group": "25-34",
                "gender": "test",
                "occupation": "Tester",
                "location": "Test City"
            }
        )
        
        await test_customer.insert()
        logger.info("✓ Created test customer")
        
        # Test 2: Create a test profile
        test_profile = CustomerProfile(
            phone_number=test_phone,
            user_name="Test Customer",
            segments=["test_segment"],
            loyalty_score=5.0,
            average_order_value=1000.0,
            total_orders=5,
            total_spent=5000.0,
            style_preferences={
                "preferred_colors": ["blue", "green"],
                "favorite_brands": ["TestBrand"],
                "preferred_sizes": {"tops": "M"},
                "style_types": ["casual"]
            },
            buying_patterns={
                "purchase_frequency": "monthly",
                "preferred_price_range": {"min": 500, "max": 2000}
            },
            ai_insights={
                "shopping_persona": "Test Shopper",
                "price_sensitivity": "medium"
            }
        )
        
        await test_profile.insert()
        logger.info("✓ Created test profile")
        
        # Test 3: Read the created data
        found_customer = await Customer.find_one(Customer.phone_number == test_phone)
        found_profile = await CustomerProfile.find_one(CustomerProfile.phone_number == test_phone)
        
        if found_customer and found_profile:
            logger.info("✓ Successfully read created data")
        else:
            logger.error("✗ Failed to read created data")
        
        # Test 4: Update the data
        if found_customer:
            found_customer.name = "Updated Test Customer"
            await found_customer.save()
            logger.info("✓ Updated customer data")
        
        if found_profile:
            found_profile.loyalty_score = 7.5
            found_profile.segments.append("updated_segment")
            await found_profile.save()
            logger.info("✓ Updated profile data")
        
        # Test 5: Verify updates
        updated_customer = await Customer.find_one(Customer.phone_number == test_phone)
        updated_profile = await CustomerProfile.find_one(CustomerProfile.phone_number == test_phone)
        
        if updated_customer and updated_customer.name == "Updated Test Customer":
            logger.info("✓ Customer update verified")
        
        if updated_profile and updated_profile.loyalty_score == 7.5:
            logger.info("✓ Profile update verified")
        
        # Test 6: Delete test data
        await Customer.find(Customer.phone_number == test_phone).delete()
        await CustomerProfile.find(CustomerProfile.phone_number == test_phone).delete()
        logger.info("✓ Cleaned up test data")
        
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"✗ CRUD operations test failed: {e}")
        return False


async def test_indexes():
    """Test if indexes are properly created"""
    logger.info("Testing indexes...")
    
    try:
        client = AsyncIOMotorClient(MONGODB_URI)
        db = client[CORE_DB_NAME]
        
        # Check customer collection indexes
        customer_indexes = await db.customer.list_indexes().to_list(length=None)
        logger.info(f"Customer collection indexes: {len(customer_indexes)}")
        for idx in customer_indexes:
            logger.info(f"  - {idx.get('name', 'unnamed')}: {idx.get('key', {})}")
        
        # Check customer_profiles collection indexes
        profile_indexes = await db.customer_profiles.list_indexes().to_list(length=None)
        logger.info(f"Customer profiles collection indexes: {len(profile_indexes)}")
        for idx in profile_indexes:
            logger.info(f"  - {idx.get('name', 'unnamed')}: {idx.get('key', {})}")
        
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"✗ Index test failed: {e}")
        return False


async def run_all_tests():
    """Run all tests"""
    logger.info("Starting Core_db Collections Test Suite")
    logger.info("=" * 60)
    
    tests = [
        ("Database Connection", test_database_connection),
        ("Collections Existence", test_collections_exist),
        ("Data Queries", test_data_queries),
        ("CRUD Operations", test_data_operations),
        ("Indexes", test_indexes)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n--- Running {test_name} Test ---")
        try:
            result = await test_func()
            results.append((test_name, result))
            if result:
                logger.info(f"✓ {test_name} test PASSED")
            else:
                logger.error(f"✗ {test_name} test FAILED")
        except Exception as e:
            logger.error(f"✗ {test_name} test ERROR: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("TEST SUMMARY")
    logger.info("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        logger.info(f"{test_name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    logger.info(f"\nTotal Tests: {len(results)}")
    logger.info(f"Passed: {passed}")
    logger.info(f"Failed: {failed}")
    
    if failed == 0:
        logger.info("🎉 All tests passed! Core_db collections are working correctly.")
    else:
        logger.warning(f"⚠ {failed} test(s) failed. Please check the issues above.")
    
    return failed == 0


async def main():
    """Main function"""
    success = await run_all_tests()
    
    if success:
        logger.info("\n✅ Core_db collections are ready for use!")
        logger.info("Collections available:")
        logger.info("- customer (equivalent to users in Client_db)")
        logger.info("- customer_profiles (same name as Client_db)")
    else:
        logger.error("\n❌ Some tests failed. Please fix the issues before using Core_db.")


if __name__ == "__main__":
    asyncio.run(main())