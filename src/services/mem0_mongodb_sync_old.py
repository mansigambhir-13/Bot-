"""
Mem0 to MongoDB Sync Service
Synchronizes customer memories from Mem0 to MongoDB for analytics
"""
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta, timezone
import logging
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

# Models are deprecated - using direct MongoDB access
# from ..models.database import User
# from ..models.customer_profile import CustomerProfile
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
        self._mongo_uri = None
        
    def _get_mongo_uri(self) -> str:
        """Get MongoDB URI from environment"""
        if not self._mongo_uri:
            import os
            self._mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        return self._mongo_uri
    
    async def sync_user_memories(self, phone_number: str, force: bool = False) -> Dict[str, Any]:
        """
        Sync memories for a specific user
        
        Args:
            phone_number: User's phone number
            force: Force sync even if recently synced
            
        Returns:
            Sync result with status and updated data
        """
        async with self._sync_lock:
            try:
                logger.info(f"Starting sync for user: {phone_number}")
                
                # Get user from Core_db
                client = AsyncIOMotorClient(self._get_mongo_uri())
                core_db = client['Core_db']
                user_collection = core_db['customer']
                user = await user_collection.find_one({"phone_number": phone_number})
                if not user:
                    logger.warning(f"User not found: {phone_number}")
                    return {"status": "error", "message": "User not found"}
                
                # Check if sync is needed
                profile_collection = core_db['customer_profiles']
                profile = await profile_collection.find_one({"phone_number": phone_number})
                
                if profile and not force:
                    last_sync = profile.mem0_sync.get("last_sync")
                    if last_sync:
                        # Ensure the datetime is timezone-aware
                        last_sync_time = datetime.fromisoformat(last_sync)
                        if last_sync_time.tzinfo is None:
                            # If naive, assume UTC
                            last_sync_time = last_sync_time.replace(tzinfo=timezone.utc)
                        if datetime.now(timezone.utc) - last_sync_time < timedelta(minutes=30):
                            logger.info(f"Skipping sync for {phone_number} - recently synced")
                            return {"status": "skipped", "message": "Recently synced"}
                
                # Fetch memories from Mem0
                memories = await self._fetch_user_memories(phone_number)
                
                if not memories:
                    logger.info(f"No memories found for {phone_number}")
                    return {"status": "no_memories", "message": "No memories to sync"}
                
                # Parse memories using LLM
                extracted_data = await self.parser.parse_memories(memories, phone_number)
                
                # Update User model with basic info
                await self._update_user(user, extracted_data)
                
                # Update or create CustomerProfile
                profile = await self._update_customer_profile(user, phone_number, extracted_data)
                
                logger.info(f"Successfully synced {len(memories)} memories for {phone_number}")
                
                return {
                    "status": "success",
                    "memories_synced": len(memories),
                    "segments": profile.segments,
                    "last_sync": profile.mem0_sync["last_sync"]
                }
                
            except Exception as e:
                logger.error(f"Error syncing memories for {phone_number}: {e}")
                return {"status": "error", "message": str(e)}
    
    async def _fetch_user_memories(self, phone_number: str) -> List[Dict[str, Any]]:
        """Fetch all memories for a user from Mem0"""
        try:
            # Initialize Mem0 if needed
            if not await self.mem0_manager.initialize():
                logger.error("Failed to initialize Mem0")
                return []
            
            # Use the correct method name
            memories = self.mem0_manager.memory.get_all(
                user_id=phone_number,
                limit=100  # Adjust based on needs
            )
            
            # Handle different response formats
            if isinstance(memories, dict) and 'results' in memories:
                return memories['results']
            elif isinstance(memories, list):
                return memories
            else:
                logger.warning(f"Unexpected memories format: {type(memories)}")
                return []
        except Exception as e:
            logger.error(f"Error fetching memories: {e}")
            return []
    
    async def _update_user(self, user: Dict[str, Any], extracted_data: Dict[str, Any]):
        """Update User model with extracted basic information"""
        personal_info = extracted_data.get("personal_info", {})
        
        # Update basic fields
        if personal_info.get("full_name"):
            user.name = personal_info["full_name"]
            # Also update in personal_info dict
            user.personal_info["full_name"] = personal_info["full_name"]
        
        if personal_info.get("email"):
            user.email = personal_info["email"]
        
        # Update personal_info fields
        for field in ["age_group", "occupation", "location", "gender"]:
            if personal_info.get(field):
                user.personal_info[field] = personal_info[field]
        
        # Update addresses if provided
        addresses_data = extracted_data.get("addresses", [])
        if addresses_data:
            user.addresses = addresses_data
        
        # Update activity
        user.last_active = datetime.now(timezone.utc)
        
        # Mark that user has a profile
        user.has_profile = True
        
        await user.save()
    
    async def _update_customer_profile(
        self, 
        user: User, 
        phone_number: str, 
        extracted_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update or create CustomerProfile with extracted data"""
        
        # Access Core_db customer_profiles collection directly
        client = AsyncIOMotorClient(self._get_mongo_uri())
        core_db = client['Core_db']
        profile_collection = core_db['customer_profiles']
        
        # Find or create profile
        profile = await profile_collection.find_one({"phone_number": phone_number})
        
        if not profile:
            profile = {
                "phone_number": phone_number,
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc)
            }
        
        # Update all fields from extracted data except personal_info and addresses
        for key, value in extracted_data.items():
            if key not in ["personal_info", "addresses"] and hasattr(profile, key):
                setattr(profile, key, value)
        
        # Save profile
        await profile.save()
        
        return profile
    
    async def batch_sync_all_users(self, limit: int = 50):
        """
        Batch sync all users with memories
        Should be run periodically (e.g., every 30 minutes)
        """
        try:
            logger.info("Starting batch sync for all users")
            
            # Get users who need sync
            users_to_sync = await User.find(
                User.has_profile == False
            ).limit(limit).to_list()
            
            # Also get users who haven't been synced recently
            one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
            recent_users = await User.find(
                User.last_active > one_hour_ago
            ).limit(limit).to_list()
            
            all_users = list({u.phone_number: u for u in (users_to_sync + recent_users)}.values())
            
            results = {
                "success": 0,
                "failed": 0,
                "skipped": 0
            }
            
            for user in all_users:
                result = await self.sync_user_memories(user.phone_number)
                results[result["status"]] = results.get(result["status"], 0) + 1
                
                # Small delay to avoid rate limits
                await asyncio.sleep(1)
            
            logger.info(f"Batch sync completed: {results}")
            return results
            
        except Exception as e:
            logger.error(f"Error in batch sync: {e}")
            return {"error": str(e)}
    
    async def real_time_update(
        self, 
        phone_number: str, 
        new_memory: str,
        memory_type: Optional[str] = None
    ):
        """
        Real-time update for a single new memory
        Called after each conversation
        """
        try:
            # Get existing profile
            profile = await CustomerProfile.find_one(
                CustomerProfile.phone_number == phone_number
            )
            
            if not profile:
                # Full sync if no profile exists
                return await self.sync_user_memories(phone_number)
            
            # Extract specific facts from the new memory
            updates = {}
            
            # Try to extract different types of information
            # Note: name and email updates should go to User model, not CustomerProfile
            user_updates = {}
            
            if "name" in new_memory.lower():
                name = await self.parser.extract_single_fact(new_memory, "name")
                if name:
                    user_updates["name"] = name
                    user_updates["personal_info.full_name"] = name
            
            if "@" in new_memory:
                email = await self.parser.extract_single_fact(new_memory, "email")
                if email:
                    user_updates["email"] = email
            
            # Update User model if we have user updates
            if user_updates:
                user = await User.find_one(User.phone_number == phone_number)
                if user:
                    for key, value in user_updates.items():
                        if "." in key:
                            parent, child = key.split(".", 1)
                            if hasattr(user, parent):
                                getattr(user, parent)[child] = value
                        else:
                            setattr(user, key, value)
                    await user.save()
            
            if any(word in new_memory.lower() for word in ["budget", "price", "cost", "₹", "$"]):
                budget = await self.parser.extract_single_fact(new_memory, "budget")
                if budget:
                    updates["buying_patterns.preferred_price_range"] = budget
            
            # Update profile if we found any new information
            if updates:
                for key, value in updates.items():
                    # Handle nested updates
                    if "." in key:
                        parent, child = key.split(".", 1)
                        if hasattr(profile, parent):
                            parent_obj = getattr(profile, parent)
                            if isinstance(parent_obj, dict):
                                parent_obj[child] = value
                    else:
                        setattr(profile, key, value)
                
                # Update metadata
                profile.mem0_sync["last_sync"] = datetime.now(timezone.utc).isoformat()
                profile.mem0_sync["memories_count"] += 1
                
                await profile.save()
                
                logger.info(f"Real-time update completed for {phone_number}")
                return {"status": "updated", "fields": list(updates.keys())}
            
            return {"status": "no_updates", "message": "No extractable information"}
            
        except Exception as e:
            logger.error(f"Error in real-time update: {e}")
            return {"status": "error", "message": str(e)}
    
    async def get_customer_insights(self, phone_number: str) -> Optional[Dict[str, Any]]:
        """
        Get customer insights from the profile
        """
        profile = await CustomerProfile.find_one(
            CustomerProfile.phone_number == phone_number
        )
        
        if not profile:
            return None
        
        # Also get the user for personal_info
        user = await User.find_one(User.phone_number == phone_number)
        if not user:
            return None
        
        return {
            "personal_info": user.personal_info,
            "addresses": user.addresses,
            "segments": profile.segments,
            "preferences": profile.style_preferences,
            "buying_patterns": profile.buying_patterns,
            "ai_insights": profile.ai_insights,
            "last_sync": profile.mem0_sync.get("last_sync"),
            "profile_completeness": await self._calculate_profile_completeness(profile, user)
        }
    
    async def _calculate_profile_completeness(self, profile: CustomerProfile, user: User) -> float:
        """Calculate how complete the profile is (0-100%)"""
        total_fields = 0
        filled_fields = 0
        
        # Check personal info from User model
        for field, value in user.personal_info.items():
            total_fields += 1
            if value:
                filled_fields += 1
        
        # Check addresses from User model
        if user.addresses:
            filled_fields += 1
        total_fields += 1
        
        # Check preferences
        if profile.style_preferences.get("preferred_colors"):
            filled_fields += 1
        total_fields += 1
        
        if profile.style_preferences.get("favorite_brands"):
            filled_fields += 1
        total_fields += 1
        
        # Check segments
        if profile.segments:
            filled_fields += 1
        total_fields += 1
        
        # Check buying patterns
        if profile.buying_patterns.get("preferred_price_range", {}).get("max", 0) > 0:
            filled_fields += 1
        total_fields += 1
        
        return (filled_fields / total_fields * 100) if total_fields > 0 else 0


# Singleton instance
_sync_service = None

def get_sync_service() -> Mem0MongoDBSync:
    """Get or create sync service singleton"""
    global _sync_service
    if _sync_service is None:
        _sync_service = Mem0MongoDBSync()
    return _sync_service