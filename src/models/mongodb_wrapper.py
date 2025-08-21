"""
MongoDB wrapper for sync operations
"""
import os
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
import logging
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure

logger = logging.getLogger(__name__)


class MongoDB:
    """MongoDB wrapper for synchronous operations"""
    
    def __init__(self):
        self.client: Optional[MongoClient] = None
        self.db = None
        self.connected = False
        
    def connect_sync(self) -> bool:
        """Connect to MongoDB synchronously"""
        try:
            mongo_uri = os.getenv("MONGODB_URI")
            if not mongo_uri:
                raise ValueError("MONGODB_URI environment variable is required")
            db_name = os.getenv("DB_NAME", "Onestep")
            
            self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.admin.command('ping')
            
            self.db = self.client[db_name]
            self.connected = True
            logger.info(f"Connected to MongoDB: {db_name}")
            return True
            
        except (ConnectionFailure, OperationFailure) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            self.connected = False
            return False
            
    def close_connection_sync(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            self.connected = False
            logger.info("MongoDB connection closed")
            
    def store_tryon_session_sync(
        self,
        user_phone: str,
        product_sku: str,
        user_image_url: str,
        product_image_url: str,
        generated_image_url: str
    ) -> bool:
        """Store try-on session in database"""
        if not self.connected or not self.db:
            logger.error("MongoDB not connected")
            return False
            
        try:
            # Get user by phone number
            users_collection = self.db["cloths_collection_users"]
            user = users_collection.find_one({"phone_number": user_phone})
            
            if not user:
                # Create user if doesn't exist
                user = {
                    "phone_number": user_phone,
                    "created_at": datetime.now(timezone.utc)
                }
                result = users_collection.insert_one(user)
                user["_id"] = result.inserted_id
                
            # Store try-on session
            sessions_collection = self.db["cloths_collection_tryon_sessions"]
            session_doc = {
                "user_id": str(user["_id"]),
                "clothes_id": product_sku,
                "user_image_url": user_image_url,
                "product_image_url": product_image_url,
                "generated_image_url": generated_image_url,
                "created_at": datetime.now(timezone.utc)
            }
            
            sessions_collection.insert_one(session_doc)
            logger.info(f"Try-on session stored for user {user_phone}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to store try-on session: {e}")
            return False
            
    def create_order_sync(self, order_doc: Dict[str, Any]) -> bool:
        """Create order in database"""
        if not self.connected or not self.db:
            logger.error("MongoDB not connected")
            return False
            
        try:
            orders_collection = self.db["cloths_collection_orders"]
            
            # Get user by phone number
            users_collection = self.db["cloths_collection_users"]
            user = users_collection.find_one({"phone_number": order_doc["phone_number"]})
            
            if not user:
                # Create user if doesn't exist
                user = {
                    "phone_number": order_doc["phone_number"],
                    "name": order_doc.get("contact_info", {}).get("name"),
                    "created_at": datetime.now(timezone.utc)
                }
                result = users_collection.insert_one(user)
                user["_id"] = result.inserted_id
            
            # Add user_id to order
            order_doc["user_id"] = str(user["_id"])
            
            # Store order
            orders_collection.insert_one(order_doc)
            logger.info(f"Order {order_doc['order_id']} created in MongoDB")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create order: {e}")
            return False
            
    def get_cloth_product_sync(self, query_filter: Dict[str, Any] = None, include_images: bool = True) -> List[Dict[str, Any]]:
        """Get clothes from database with optional filters"""
        if not self.connected or self.db is None:
            logger.error("MongoDB not connected")
            return []
            
        try:
            clothes_collection = self.db["cloths_collection_clothes"]
            logger.info(f"Querying collection: cloths_collection_clothes in database: {self.db.name}")
            
            # Use empty filter if none provided
            if query_filter is None:
                query_filter = {}
            
            logger.info(f"Query filter: {query_filter}")
            
            # Define projection based on include_images
            projection = None
            if not include_images:
                projection = {
                    "main_image_url": 0,
                    "gallery_urls": 0
                }
            
            # Fetch all documents
            clothes = list(clothes_collection.find(query_filter, projection))
            logger.info(f"Raw query returned {len(clothes)} documents")
            
            # Convert ObjectId to string for JSON serialization
            for item in clothes:
                if "_id" in item:
                    item["_id"] = str(item["_id"])
                # Ensure required fields exist
                if "main_image_url" not in item and include_images:
                    item["main_image_url"] = ""
                if "gallery_urls" not in item and include_images:
                    item["gallery_urls"] = []
            
            logger.info(f"Retrieved {len(clothes)} clothes items")
            return clothes
            
        except Exception as e:
            logger.error(f"Failed to get clothes: {e}")
            return []