"""
Setup script for follow-up events MongoDB collections
Creates necessary collections and indexes
"""
import asyncio
import os
import sys
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import logging

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def setup_followup_collections():
    """Setup follow-up events collection with indexes"""
    
    # Get MongoDB connection details
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("DB_NAME", "Core_db")  # Updated to Core_db
    
    if not mongo_uri:
        logger.error("MONGODB_URI environment variable is required")
        return False
        
    try:
        # Connect to MongoDB
        client = AsyncIOMotorClient(mongo_uri)
        db = client[db_name]
        
        logger.info(f"Connected to MongoDB database: {db_name}")
        
        # Create followup_events collection if it doesn't exist
        collection_names = await db.list_collection_names()
        
        if "followup_events" not in collection_names:
            await db.create_collection("followup_events")
            logger.info("Created followup_events collection")
        else:
            logger.info("followup_events collection already exists")
            
        # Get the collection
        collection = db["followup_events"]
        
        # Drop existing indexes (except _id)
        await collection.drop_indexes()
        logger.info("Dropped existing indexes")
        
        # Create indexes
        indexes = [
            # Single field indexes
            ("event_id", 1),  # Unique event identifier
            ("user_phone", 1),  # For user queries
            ("event_type", 1),  # For filtering by type
            ("status", 1),  # For active/completed queries
            ("created_at", -1),  # For sorting by creation date
            
            # Compound indexes
            ([("status", 1), ("next_message_due", 1)]),  # For finding due messages
            ([("user_phone", 1), ("event_type", 1), ("status", 1)]),  # For user event queries
            ([("event_type", 1), ("status", 1), ("created_at", -1)]),  # For event type queries
        ]
        
        for index in indexes:
            if isinstance(index, tuple):
                # Single field index
                field, direction = index
                await collection.create_index([(field, direction)])
                logger.info(f"Created index on {field}")
            else:
                # Compound index
                await collection.create_index(index)
                logger.info(f"Created compound index on {[f[0] for f in index]}")
                
        # Create unique index on event_id
        await collection.create_index("event_id", unique=True)
        logger.info("Created unique index on event_id")
        
        # Create TTL index for automatic cleanup (optional)
        # This will automatically delete completed/cancelled events after 90 days
        await collection.create_index(
            "completed_at",
            expireAfterSeconds=90 * 24 * 60 * 60  # 90 days
        )
        logger.info("Created TTL index for automatic cleanup")
        
        # Insert sample events for testing
        sample_events = [
            {
                "event_id": "sample-cart-001",
                "user_phone": "+919999999999",
                "event_type": "cart_item_added",
                "event_data": {
                    "product": {
                        "sku": "TSH001",
                        "name": "Blue Cotton T-Shirt",
                        "price": 799,
                        "size": "L",
                        "color": "Blue",
                        "category": "tshirt"
                    },
                    "cart_item_id": "cart-item-001",
                    "quantity": 1,
                    "total_cart_value": 799,
                    "cart_item_count": 1
                },
                "event_timestamp": datetime.now(timezone.utc),
                "followup_config": {
                    "message_type": "cart_reminder",
                    "schedule": [
                        {"delay_hours": 2, "template": "cart_gentle_reminder"},
                        {"delay_hours": 24, "template": "cart_urgency"},
                        {"delay_hours": 72, "template": "cart_discount_offer"}
                    ],
                    "max_messages": 3,
                    "stop_on_purchase": True
                },
                "status": "active",
                "messages_sent": [],
                "next_message_due": datetime.now(timezone.utc),
                "created_at": datetime.now(timezone.utc),
                "last_updated": datetime.now(timezone.utc)
            },
            {
                "event_id": "sample-order-001",
                "user_phone": "+919999999998",
                "event_type": "order_placed",
                "event_data": {
                    "order_id": "ORD-2024-001",
                    "items": [{
                        "sku": "DRS001",
                        "name": "Floral Summer Dress",
                        "price": 1299,
                        "quantity": 1,
                        "size": "M",
                        "color": "Pink"
                    }],
                    "total_amount": 1299,
                    "order_status": "confirmed",
                    "expected_delivery": "2024-01-20"
                },
                "event_timestamp": datetime.now(timezone.utc),
                "followup_config": {
                    "message_type": "review_request",
                    "schedule": [
                        {"delay_hours": 24, "template": "delivery_confirmation"},
                        {"delay_hours": 168, "template": "review_request"},
                        {"delay_hours": 336, "template": "review_reminder"}
                    ],
                    "max_messages": 3,
                    "stop_on_review": True
                },
                "status": "active",
                "messages_sent": [
                    {
                        "sent_at": datetime.now(timezone.utc),
                        "template": "delivery_confirmation",
                        "message_id": "msg-001",
                        "status": "sent"
                    }
                ],
                "next_message_due": datetime.now(timezone.utc),
                "created_at": datetime.now(timezone.utc),
                "last_updated": datetime.now(timezone.utc)
            }
        ]
        
        # Check if sample events already exist
        existing_count = await collection.count_documents({"event_id": {"$in": ["sample-cart-001", "sample-order-001"]}})
        
        if existing_count == 0:
            # Insert sample events
            await collection.insert_many(sample_events)
            logger.info(f"Inserted {len(sample_events)} sample events")
        else:
            logger.info("Sample events already exist")
            
        # Display collection statistics
        stats = await db.command("collStats", "followup_events")
        logger.info(f"Collection statistics:")
        logger.info(f"  - Document count: {stats['count']}")
        logger.info(f"  - Collection size: {stats['size']} bytes")
        logger.info(f"  - Index count: {len(stats['indexSizes'])}")
        
        # Display sample queries
        logger.info("\nSample queries:")
        
        # Query 1: Find due events
        due_events = await collection.count_documents({
            "status": "active",
            "next_message_due": {"$lte": datetime.now(timezone.utc)}
        })
        logger.info(f"  - Due events: {due_events}")
        
        # Query 2: Find active cart events
        active_carts = await collection.count_documents({
            "event_type": "cart_item_added",
            "status": "active"
        })
        logger.info(f"  - Active cart events: {active_carts}")
        
        # Query 3: Find active order events
        active_orders = await collection.count_documents({
            "event_type": "order_placed",
            "status": "active"
        })
        logger.info(f"  - Active order events: {active_orders}")
        
        logger.info("\nFollow-up collections setup completed successfully!")
        
        # Close connection
        client.close()
        
        return True
        
    except Exception as e:
        logger.error(f"Error setting up follow-up collections: {e}")
        return False


async def verify_setup():
    """Verify the follow-up collections setup"""
    
    mongo_uri = os.getenv("MONGODB_URI")
    db_name = os.getenv("DB_NAME", "Onestep")
    
    if not mongo_uri:
        logger.error("MONGODB_URI environment variable is required")
        return
        
    try:
        # Connect to MongoDB
        client = AsyncIOMotorClient(mongo_uri)
        db = client[db_name]
        
        # Check if collection exists
        collection_names = await db.list_collection_names()
        if "followup_events" not in collection_names:
            logger.error("followup_events collection not found!")
            return
            
        collection = db["followup_events"]
        
        # List indexes
        indexes = await collection.list_indexes().to_list(length=None)
        logger.info("\nIndexes on followup_events collection:")
        for index in indexes:
            logger.info(f"  - {index['name']}: {index['key']}")
            
        # Check document structure
        sample_doc = await collection.find_one()
        if sample_doc:
            logger.info("\nSample document structure:")
            for key in sample_doc.keys():
                logger.info(f"  - {key}: {type(sample_doc[key]).__name__}")
                
        client.close()
        
    except Exception as e:
        logger.error(f"Error verifying setup: {e}")


if __name__ == "__main__":
    print("Follow-Up Events Collection Setup")
    print("=" * 50)
    
    # Run setup
    success = asyncio.run(setup_followup_collections())
    
    if success:
        print("\n" + "=" * 50)
        print("Verifying setup...")
        asyncio.run(verify_setup())
        
        print("\n" + "=" * 50)
        print("Setup completed successfully!")
        print("\nTo start the follow-up scheduler, run:")
        print("  celery -A src.tasks.followup_tasks worker -Q followup_queue --loglevel=info")
        print("\nTo start the periodic task scheduler, run:")
        print("  celery -A src.tasks.followup_tasks beat --loglevel=info")
    else:
        print("\nSetup failed! Please check the error messages above.")