"""
MongoDB Data Loader Service
Loads user data from MongoDB collections for session initialization
"""
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
import os

# No model imports needed - using direct MongoDB access

logger = logging.getLogger(__name__)


class MongoDBDataLoader:
    """Service to load and format user data from MongoDB"""
    
    def __init__(self):
        self.mongo_uri = os.getenv("MONGODB_URI")
        self.db_name = os.getenv("DB_NAME", "Onestep")
        self._client = None
        
    async def _ensure_connection(self):
        """Ensure MongoDB connection is established"""
        if not self._client:
            self._client = AsyncIOMotorClient(self.mongo_uri)
            
            # No Beanie initialization needed - accessing collections directly
            logger.info("MongoDB connection established - using direct collection access")
            
    async def load_user_data(self, phone_number: str) -> Optional[Dict[str, Any]]:
        """
        Load user data from Core_db customer collection
        
        Args:
            phone_number: User's phone number
            
        Returns:
            User document dict or None
        """
        try:
            await self._ensure_connection()
            # Access Core_db customer collection directly
            core_db = self._client['Core_db']
            customer_collection = core_db['customer']
            
            user = await customer_collection.find_one({"phone_number": phone_number})
            
            if user:
                logger.info(f"Loaded user data for {phone_number}")
            else:
                logger.debug(f"No user found for {phone_number}")
                
            return user
            
        except Exception as e:
            logger.error(f"Error loading user data: {e}")
            return None
    
    async def load_customer_profile(self, phone_number: str) -> Optional[Dict[str, Any]]:
        """
        Load customer profile data
        
        Args:
            phone_number: User's phone number
            
        Returns:
            CustomerProfile document or None
        """
        try:
            await self._ensure_connection()
            # Access Core_db customer_profiles collection directly
            core_db = self._client['Core_db']
            profile_collection = core_db['customer_profiles']
            
            profile = await profile_collection.find_one({"phone_number": phone_number})
            
            if profile:
                logger.info(f"Loaded customer profile for {phone_number}")
            else:
                logger.debug(f"No customer profile found for {phone_number}")
                
            return profile
            
        except Exception as e:
            logger.error(f"Error loading customer profile: {e}")
            return None
    
    async def load_all_user_data(self, phone_number: str) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """
        Load both user and customer profile data
        
        Args:
            phone_number: User's phone number
            
        Returns:
            Tuple of (User, CustomerProfile) or (None, None)
        """
        user = await self.load_user_data(phone_number)
        profile = await self.load_customer_profile(phone_number)
        
        return user, profile
    
    def format_for_session(self, user: Optional[Dict[str, Any]], profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Format MongoDB data for session structure
        
        Args:
            user: User document from MongoDB
            profile: CustomerProfile document from MongoDB
            
        Returns:
            Formatted data matching session structure
        """
        session_data = {}
        
        # Format user data
        if user:
            session_data["user_info"] = {
                "name": user.get("name", ""),
                "email": user.get("email", ""),
                "location": user.get("personal_info", {}).get("location", ""),
                "phone_verified": True,
                "whatsapp_opt_in": user.get("whatsapp_opt_in", True)
            }
            
            # Personal profile
            personal_info = user.get("personal_info", {})
            if personal_info:
                session_data["user_physical_profile"] = {
                    "age_group": personal_info.get("age_group", ""),
                    "gender": personal_info.get("gender", ""),
                    "occupation": personal_info.get("occupation", "")
                }
            
            # Purchase patterns
            first_purchase = user.get("first_purchase_date")
            last_active = user.get("last_active")
            session_data["user_purchase_pattern"] = {
                "total_purchases": user.get("total_orders", 0),
                "lifetime_value": user.get("total_spent", 0),
                "first_purchase_date": first_purchase.isoformat() if isinstance(first_purchase, datetime) else first_purchase,
                "last_active": last_active.isoformat() if isinstance(last_active, datetime) else last_active
            }
            
            # Addresses
            addresses = user.get("addresses", [])
            if addresses:
                session_data["addresses"] = addresses
        
        # Format customer profile data
        if profile:
            # Segments
            session_data["user_segments"] = profile.get("segments", [])
            
            # Loyalty metrics
            loyalty_score = profile.get("loyalty_score", 0)
            session_data["loyalty_metrics"] = {
                "score": loyalty_score,
                "tier": self._get_loyalty_tier(loyalty_score)
            }
            
            # Style preferences
            style_prefs = profile.get("style_preferences", {})
            if style_prefs:
                session_data["style_preferences"] = {
                    "preferred_colors": style_prefs.get("preferred_colors", []),
                    "favorite_brands": style_prefs.get("favorite_brands", []),
                    "preferred_sizes": style_prefs.get("preferred_sizes", {}),
                    "style_types": style_prefs.get("style_types", []),
                    "fabric_preferences": style_prefs.get("fabric_preferences", []),
                    "occasion_preferences": style_prefs.get("occasion_preferences", [])
                }
            
            # Buying patterns
            buying_patterns = profile.get("buying_patterns", {})
            if buying_patterns:
                session_data["buying_patterns"] = {
                    "average_order_value": buying_patterns.get("average_order_value", 0),
                    "preferred_price_range": buying_patterns.get("preferred_price_range", {"min": 0, "max": 0}),
                    "purchase_frequency": buying_patterns.get("purchase_frequency", ""),
                    "seasonal_patterns": buying_patterns.get("seasonal_patterns", []),
                    "preferred_categories": buying_patterns.get("preferred_categories", []),
                    "budget_consciousness": buying_patterns.get("budget_consciousness", "medium")
                }
            
            # AI insights
            ai_insights = profile.get("ai_insights", {})
            if ai_insights:
                session_data["ai_insights"] = {
                    "personality_traits": ai_insights.get("personality_traits", []),
                    "shopping_motivations": ai_insights.get("shopping_motivations", []),
                    "price_sensitivity": ai_insights.get("price_sensitivity", "medium"),
                    "decision_making_style": ai_insights.get("decision_making_style", ""),
                    "churn_risk": ai_insights.get("churn_risk", "low"),
                    "loyalty_score": ai_insights.get("loyalty_score", 0.0)
                }
            
            # Communication preferences
            communication = profile.get("communication", {})
            if communication:
                session_data["communication_preferences"] = {
                    "preferred_language": communication.get("preferred_language", "en"),
                    "message_frequency": profile.communication.get("message_frequency_preference", "medium"),
                    "preferred_times": profile.communication.get("preferred_communication_times", []),
                    "opt_in_promotions": profile.communication.get("opt_in_promotions", True)
                }
        
        return session_data
    
    def _get_loyalty_tier(self, score: float) -> str:
        """
        Determine loyalty tier based on score
        
        Args:
            score: Loyalty score (0-10)
            
        Returns:
            Tier name
        """
        if score >= 9:
            return "platinum"
        elif score >= 7:
            return "gold"
        elif score >= 5:
            return "silver"
        else:
            return "bronze"
    
    async def close(self):
        """Close MongoDB connection"""
        if self._client:
            self._client.close()
            self._client = None


# Singleton instance
_loader_instance = None

def get_mongodb_loader() -> MongoDBDataLoader:
    """Get singleton MongoDB loader instance"""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = MongoDBDataLoader()
    return _loader_instance