"""
Mem0 to MongoDB Sync Service
Synchronizes customer memories from Mem0 to MongoDB for analytics
"""
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta, timezone
import logging
from motor.motor_asyncio import AsyncIOMotorClient
import os

from ..core.llm_memory_parser import LLMMemoryParser
from ..memory.mem0_manager import Mem0Manager

logger = logging.getLogger(__name__)


class Mem0MongoDBSync:
    """
    Service to sync Mem0 memories to MongoDB using LLM extraction
    """
    
    def __init__(self):
        self.mem0_manager = Mem0Manager()
        self.parser = LLMMemoryParser()
        self._sync_lock = asyncio.Lock()
        self._last_batch_sync = datetime.now(timezone.utc)
        self._mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        self._client = None
        
    async def _get_db_collections(self):
        """Get MongoDB collections"""
        if not self._client:
            self._client = AsyncIOMotorClient(self._mongo_uri)
        
        core_db = self._client['Core_db']
        return {
            'customers': core_db['customers'],
            'customer_profiles': core_db['customer_profiles']
        }
    
    async def sync_user_memories(self, phone_number: str, force: bool = False) -> Dict[str, Any]:
        """
        Sync memories for a specific user
        """
        async with self._sync_lock:
            try:
                logger.info(f"Starting sync for user: {phone_number}")
                
                # Get collections
                collections = await self._get_db_collections()
                customers = collections['customers']
                customer_profiles = collections['customer_profiles']
                
                # Get user from Core_db
                user = await customers.find_one({"phone_number": phone_number})
                if not user:
                    logger.warning(f"User not found: {phone_number}")
                    return {"status": "error", "message": "User not found"}
                
                # Check if sync is needed
                profile = await customer_profiles.find_one({"phone_number": phone_number})
                
                if profile and not force:
                    last_sync = profile.get("mem0_sync", {}).get("last_sync")
                    if last_sync:
                        # Ensure the datetime is timezone-aware
                        if isinstance(last_sync, str):
                            last_sync_time = datetime.fromisoformat(last_sync)
                        else:
                            last_sync_time = last_sync
                            
                        if last_sync_time.tzinfo is None:
                            last_sync_time = last_sync_time.replace(tzinfo=timezone.utc)
                            
                        if datetime.now(timezone.utc) - last_sync_time < timedelta(minutes=30):
                            logger.info(f"Skipping sync for {phone_number} - recently synced")
                            return {"status": "skipped", "message": "Recently synced"}
                
                # Fetch memories from Mem0
                memories = await self._fetch_user_memories(phone_number)
                if not memories:
                    logger.info(f"No memories found for {phone_number}")
                    return {"status": "success", "memories_synced": 0}
                
                # Parse and extract structured data
                extracted_data = await self.parser.parse_memories(memories)
                logger.info(f"Extracted data: {list(extracted_data.keys())}")
                
                # Update user data
                await self._update_user(customers, phone_number, extracted_data)
                
                # Update or create customer profile
                profile = await self._update_customer_profile(
                    customer_profiles, phone_number, extracted_data
                )
                
                # Update sync metadata
                await customer_profiles.update_one(
                    {"phone_number": phone_number},
                    {
                        "$set": {
                            "mem0_sync.last_sync": datetime.now(timezone.utc),
                            "mem0_sync.total_memories": len(memories),
                            "mem0_sync.sync_version": "2.0"
                        }
                    }
                )
                
                logger.info(f"Successfully synced {len(memories)} memories for {phone_number}")
                return {
                    "status": "success",
                    "memories_synced": len(memories),
                    "profile_updated": True
                }
                
            except Exception as e:
                logger.error(f"Error syncing user {phone_number}: {e}")
                import traceback
                logger.error(traceback.format_exc())
                return {"status": "error", "message": str(e)}
    
    async def _fetch_user_memories(self, phone_number: str) -> List[Dict[str, Any]]:
        """Fetch all memories for a user from Mem0"""
        try:
            # Initialize Mem0 if needed
            if not await self.mem0_manager.initialize():
                logger.error("Failed to initialize Mem0")
                return []
            
            # Get user context (memories)
            context = await self.mem0_manager.get_user_context(
                user_id=phone_number,
                limit=100  # Get more memories for comprehensive profile
            )
            
            if context and context.get("memories"):
                return context["memories"]
            else:
                return []
        except Exception as e:
            logger.error(f"Error fetching memories: {e}")
            return []
    
    async def _update_user(self, customers_collection, phone_number: str, extracted_data: Dict[str, Any]):
        """Update customers collection with extracted basic information"""
        personal_info = extracted_data.get("personal_info", {})
        
        update_data = {}
        
        # Update basic fields
        if personal_info.get("full_name"):
            update_data["name"] = personal_info["full_name"]
        
        if personal_info.get("email"):
            update_data["email"] = personal_info["email"]
        
        # Update personal_info fields
        for field in ["age_group", "occupation", "location", "gender"]:
            if personal_info.get(field):
                update_data[f"personal_info.{field}"] = personal_info[field]
        
        # Update addresses if provided
        addresses_data = extracted_data.get("addresses", [])
        if addresses_data:
            update_data["addresses"] = addresses_data
        
        # Update activity
        update_data["last_active"] = datetime.now(timezone.utc)
        
        # Update in MongoDB
        if update_data:
            await customers_collection.update_one(
                {"phone_number": phone_number},
                {"$set": update_data}
            )
    
    async def _update_customer_profile(
        self, 
        profile_collection,
        phone_number: str, 
        extracted_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update or create customer_profiles with extracted data"""
        
        # Find existing profile
        profile = await profile_collection.find_one({"phone_number": phone_number})
        
        if not profile:
            # Create new profile
            profile = {
                "phone_number": phone_number,
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
                "segments": [],
                "loyalty_score": 0.0
            }
        
        # Update fields from extracted data
        update_data = {
            "updated_at": datetime.now(timezone.utc)
        }
        
        # Map extracted data to profile fields
        if "style_preferences" in extracted_data:
            update_data["style_preferences"] = extracted_data["style_preferences"]
            
        if "buying_patterns" in extracted_data:
            update_data["buying_patterns"] = extracted_data["buying_patterns"]
            
        if "ai_insights" in extracted_data:
            update_data["ai_insights"] = extracted_data["ai_insights"]
            
        if "segments" in extracted_data:
            update_data["segments"] = extracted_data["segments"]
            
        # Update profile in MongoDB
        if profile.get("_id"):
            # Update existing
            await profile_collection.update_one(
                {"phone_number": phone_number},
                {"$set": update_data}
            )
        else:
            # Insert new
            profile.update(update_data)
            await profile_collection.insert_one(profile)
        
        return profile
    
    async def batch_sync_all_users(self, limit: int = 50):
        """
        Batch sync all users with memories
        Should be run periodically (e.g., every 30 minutes)
        """
        try:
            logger.info("Starting batch sync for all users")
            
            # Get collections
            collections = await self._get_db_collections()
            customers = collections['customers']
            
            # Get active users from last hour
            one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
            
            cursor = customers.find({
                "last_active": {"$gt": one_hour_ago}
            }).limit(limit)
            
            results = {
                "success": 0,
                "failed": 0,
                "skipped": 0
            }
            
            async for user in cursor:
                phone_number = user.get("phone_number")
                if phone_number:
                    result = await self.sync_user_memories(phone_number)
                    if result["status"] == "success":
                        results["success"] += 1
                    elif result["status"] == "skipped":
                        results["skipped"] += 1
                    else:
                        results["failed"] += 1
            
            self._last_batch_sync = datetime.now(timezone.utc)
            logger.info(f"Batch sync completed: {results}")
            return results
            
        except Exception as e:
            logger.error(f"Error in batch sync: {e}")
            return {"error": str(e)}
    
    async def real_time_update(
        self, 
        phone_number: str, 
        new_memory: str,
        memory_type: str = "conversation"
    ) -> Dict[str, Any]:
        """
        Real-time update when new memory is added
        This is called after each conversation
        """
        try:
            # Get collections
            collections = await self._get_db_collections()
            customer_profiles = collections['customer_profiles']
            
            # Find profile
            profile = await customer_profiles.find_one({"phone_number": phone_number})
            
            if not profile:
                # Create minimal profile
                profile = {
                    "phone_number": phone_number,
                    "created_at": datetime.now(timezone.utc),
                    "updated_at": datetime.now(timezone.utc)
                }
                await customer_profiles.insert_one(profile)
            
            # Update last interaction
            await customer_profiles.update_one(
                {"phone_number": phone_number},
                {
                    "$set": {
                        "last_interaction": datetime.now(timezone.utc),
                        f"interaction_counts.{memory_type}": profile.get("interaction_counts", {}).get(memory_type, 0) + 1
                    }
                }
            )
            
            # Schedule full sync if needed (after 5 new memories)
            interaction_count = profile.get("interaction_counts", {}).get(memory_type, 0)
            if interaction_count % 5 == 0:
                # Trigger async sync
                asyncio.create_task(self.sync_user_memories(phone_number))
            
            return {"status": "updated", "trigger_sync": interaction_count % 5 == 0}
            
        except Exception as e:
            logger.error(f"Error in real-time update: {e}")
            return {"status": "error", "message": str(e)}
    
    async def get_customer_insights(self, phone_number: str) -> Optional[Dict[str, Any]]:
        """Get customer insights from MongoDB"""
        try:
            collections = await self._get_db_collections()
            
            # Get both customer and profile data
            customer = await collections['customers'].find_one({"phone_number": phone_number})
            profile = await collections['customer_profiles'].find_one({"phone_number": phone_number})
            
            if not customer:
                return None
                
            # Combine data
            insights = {
                "basic_info": {
                    "name": customer.get("name"),
                    "email": customer.get("email"),
                    "phone_number": phone_number,
                    "personal_info": customer.get("personal_info", {})
                }
            }
            
            if profile:
                insights.update({
                    "segments": profile.get("segments", []),
                    "loyalty_score": profile.get("loyalty_score", 0),
                    "style_preferences": profile.get("style_preferences", {}),
                    "buying_patterns": profile.get("buying_patterns", {}),
                    "ai_insights": profile.get("ai_insights", {}),
                    "last_sync": profile.get("mem0_sync", {}).get("last_sync")
                })
            
            return insights
            
        except Exception as e:
            logger.error(f"Error getting customer insights: {e}")
            return None


# Singleton instance
_sync_service = None

def get_sync_service() -> Mem0MongoDBSync:
    """Get singleton sync service instance"""
    global _sync_service
    if _sync_service is None:
        _sync_service = Mem0MongoDBSync()
    return _sync_service