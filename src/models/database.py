from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import os
from beanie import Document, init_beanie
from pydantic import Field
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING


# DEPRECATED: Products are stored in Supabase, not MongoDB
# class Clothes(Document):
#     sku: str = Field(..., json_schema_extra={"unique": True})
#     name: str
#     category: str
#     subcategory: Optional[str] = None
#     brand: Optional[str] = None
#     price: float
#     available_sizes: List[str] = []
#     colors: List[str] = []
#     main_image_url: str
#     gallery_urls: List[str] = []
#     tryon_ready: bool = True
#     description: Optional[str] = None
#     material: Optional[str] = None
#     created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
# 
#     class Settings:
#         name = "cloths_collection_clothes"
#         indexes = [
#             "sku",
#             "category",
#             "subcategory",
#             "price"
#         ]


# DEPRECATED: User data is now stored in Core_db customer/customer_profiles collections
# class User(Document):
#     phone_number: str = Field(..., json_schema_extra={"unique": True})
#     name: Optional[str] = None
#     email: Optional[str] = None
#     
#     # Personal Information (moved from CustomerProfile)
#     personal_info: Dict[str, Any] = Field(default_factory=lambda: {
#         "full_name": None,
#         "age_group": None,
#         "occupation": None,
#         "location": None,
#         "gender": None
#     })
#     
#     # Addresses (moved from CustomerProfile)
#     addresses: List[Dict[str, Any]] = Field(default_factory=lambda: [])
#     
#     preferences: Dict[str, Any] = Field(default_factory=dict)
#     is_active: bool = Field(default=True)
#     whatsapp_opt_in: bool = Field(default=True)
#     created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
#     last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
#     first_purchase_date: Optional[datetime] = None
#     total_orders: int = Field(default=0)
#     total_spent: float = Field(default=0.0)
#     mem0_user_id: str = Field(default="")  # Same as phone_number
#     has_profile: bool = Field(default=False)
# 
#     class Settings:
#         name = "cloths_collection_users"
#         indexes = [
#             "phone_number",
#             "email",
#             [("last_active", DESCENDING)],
#             "created_at"
#         ]


# DEPRECATED: Try-on sessions are stored in Redis, not MongoDB
# class TryOnSession(Document):
#     user_id: str
#     clothes_id: str
#     user_image_url: str
#     generated_image_url: str
#     selected_size: str
#     selected_color: str
#     created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
# 
#     class Settings:
#         name = "cloths_collection_tryon_sessions"
#         indexes = [
#             "user_id",
#             "clothes_id",
#             [("user_id", ASCENDING), ("created_at", DESCENDING)]
#         ]


# DEPRECATED: Orders are handled via API, not stored in MongoDB
# class Order(Document):
#     user_id: str
#     items: List[Dict[str, Any]]
#     contact_info: str
#     status: str = "pending"
#     created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
# 
#     class Settings:
#         name = "cloths_collection_orders"
#         indexes = [
#             "user_id",
#             "status",
#             "created_at"
#         ]


# DEPRECATED: Mem0 handles its own memory storage
# class UserMemoryProfile(Document):
#     """Store Mem0 memory metadata for users"""
#     user_id: str = Field(..., json_schema_extra={"unique": True})  # Phone number
#     total_memories: int = Field(default=0)
#     first_interaction: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
#     last_interaction: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
#     personalization_enabled: bool = Field(default=True)
#     extracted_preferences: Dict[str, Any] = Field(default_factory=dict)
#     behavioral_summary: Dict[str, Any] = Field(default_factory=dict)
#     interaction_count: int = Field(default=0)
#     
#     class Settings:
#         name = "user_memory_profiles"
#         indexes = [
#             "user_id",
#             "last_interaction"
#         ]


async def init_db(connection_string: str = None, db_name: str = None):
    """Initialize MongoDB connection and Beanie ODM"""
    # No imports needed - all models are deprecated
    
    # Use environment variables if not provided
    if not connection_string:
        connection_string = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    if not db_name:
        db_name = os.getenv("MONGODB_DATABASE", "clothing_store")
    
    client = AsyncIOMotorClient(connection_string)
    
    # No models needed - all data is in external systems:
    # - Products: Supabase
    # - Orders: API-based
    # - Customer data: Core_db (accessed directly)
    await init_beanie(
        database=client[db_name],
        document_models=[]  # Empty list - no models to initialize
    )
    return client