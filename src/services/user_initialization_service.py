"""
User Initialization Service
Handles automatic user creation and session initialization when a new user messages
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone

from src.models.database import init_db
from motor.motor_asyncio import AsyncIOMotorClient
import os
from src.core.session_manager import SessionManager

logger = logging.getLogger(__name__)


class UserInitializationService:
    """Service to handle user initialization and session setup"""
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
        self._initialized_db = False
        self._mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        self._client = None
    
    async def ensure_db_initialized(self):
        """Ensure database is initialized"""
        if not self._initialized_db:
            try:
                await init_db()
                self._initialized_db = True
                logger.info("Database initialized for user initialization service")
            except Exception as e:
                logger.error(f"Error initializing database: {e}")
    
    async def _get_db_collections(self):
        """Get MongoDB collections"""
        if not self._client:
            self._client = AsyncIOMotorClient(self._mongo_uri)
        
        core_db = self._client['Core_db']
        return {
            'customers': core_db['customers'],
            'customer_profiles': core_db['customer_profiles']
        }
    
    async def initialize_user_session(self, phone_number: str) -> Dict[str, Any]:
        """
        Initialize or update user session with database data
        
        This method:
        1. Checks if user exists in database
        2. Creates new user if not exists
        3. Loads user data into session
        4. Returns initialized session
        
        Args:
            phone_number: User's phone number
            
        Returns:
            Initialized session data
        """
        try:
            # Ensure database is initialized
            await self.ensure_db_initialized()
            
            # Get or create session
            existing_session = await self.session_manager.get_session(phone_number)
            
            # Check if already initialized
            if existing_session and existing_session.get("user_initialized", False):
                logger.info(f"Session already initialized for {phone_number}")
                return existing_session
            
            # Get collections
            collections = await self._get_db_collections()
            customers = collections['customers']
            
            # Check if user exists in database
            user = await customers.find_one({"phone_number": phone_number})
            
            if user:
                logger.info(f"User found in database: {phone_number}")
                # Load user data into session
                session = await self._load_user_to_session(user, existing_session, collections)
            else:
                logger.info(f"New user detected: {phone_number}")
                # Create new user and profile
                user = await self._create_new_user(phone_number, collections)
                session = await self._load_user_to_session(user, existing_session, collections)
            
            # Mark session as initialized
            session["user_initialized"] = True
            
            # Save updated session
            await self.session_manager.save_session(phone_number, session)
            
            logger.info(f"Session initialized successfully for {phone_number}")
            return session
            
        except Exception as e:
            logger.error(f"Error initializing user session: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            # Return basic session on error
            return await self.session_manager.get_session(phone_number)
    
    async def _create_new_user(self, phone_number: str, collections: Dict) -> Dict[str, Any]:
        """
        Create a new user and customer profile
        
        Args:
            phone_number: User's phone number
            collections: MongoDB collections dict
            
        Returns:
            Created user document
        """
        try:
            # Create user document
            user_doc = {
                "phone_number": phone_number,
                "name": None,
                "email": None,
                "personal_info": {
                    "full_name": None,
                    "age_group": None,
                    "occupation": None,
                    "location": None,
                    "gender": None
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "created_at": datetime.now(timezone.utc),
                "last_active": datetime.now(timezone.utc),
                "first_purchase_date": None,
                "total_orders": 0,
                "total_spent": 0.0,
                "addresses": []
            }
            
            # Insert into customers collection
            result = await collections['customers'].insert_one(user_doc)
            user_doc['_id'] = result.inserted_id
            
            logger.info(f"Created new user: {phone_number}")
            
            # Create basic customer profile
            profile_doc = {
                "phone_number": phone_number,
                "user_name": None,
                "segments": [],
                "loyalty_score": 0.0,
                "average_order_value": 0.0,
                "total_orders": 0,
                "total_spent": 0.0,
                "style_preferences": {
                    "preferred_colors": [],
                    "favorite_brands": [],
                    "preferred_sizes": {},
                    "style_types": [],
                    "fabric_preferences": [],
                    "occasion_preferences": []
                },
                "buying_patterns": {
                    "purchase_frequency": "unknown",
                    "preferred_price_range": {"min": 0, "max": 0},
                    "seasonal_patterns": [],
                    "preferred_categories": [],
                    "budget_consciousness": "unknown"
                },
                "ai_insights": {
                    "shopping_persona": "New User",
                    "price_sensitivity": "unknown",
                    "brand_loyalty": "unknown",
                    "decision_making_style": "unknown",
                    "churn_risk": "unknown",
                    "loyalty_score": 0.0
                },
                "communication": {
                    "preferred_language": "en",
                    "message_frequency_preference": "medium",
                    "preferred_communication_times": [],
                    "opt_in_promotions": True
                },
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc)
            }
            
            await collections['customer_profiles'].insert_one(profile_doc)
            logger.info(f"Created customer profile for: {phone_number}")
            
            return user_doc
            
        except Exception as e:
            logger.error(f"Error creating new user: {e}")
            raise
    
    async def _load_user_to_session(
        self, 
        user: Dict[str, Any], 
        session: Dict[str, Any],
        collections: Dict
    ) -> Dict[str, Any]:
        """
        Load user data from database into session
        
        Args:
            user: User document from MongoDB
            session: Existing session data
            collections: MongoDB collections dict
            
        Returns:
            Updated session data
        """
        try:
            # Update user data section
            session["user_data"] = {
                "phone": user.get("phone_number"),
                "name": user.get("name") or "",
                "email": user.get("email") or "",
                "user_segments": [],  # Will be updated from profile
                "user_behavioural_pattern": {
                    "interaction_count": 0,
                    "last_interaction": datetime.now(timezone.utc).isoformat(),
                    "preferred_communication_style": "unknown"
                },
                "user_purchase_pattern": {
                    "total_purchases": user.get("total_orders", 0),
                    "lifetime_value": user.get("total_spent", 0.0),
                    "average_order_value": 0.0,
                    "preferred_categories": [],
                    "preferred_price_range": {"min": 0, "max": 0},
                    "price_sensitivity": "unknown",
                    "preferred_brands": []
                },
                "user_physical_profile": user.get("personal_info", {}),
                "addresses": user.get("addresses", [])
            }
            
            # Update user info section
            session["user_info"] = {
                "name": user.get("name") or "",
                "email": user.get("email") or "",
                "location": user.get("personal_info", {}).get("location", ""),
                "phone_verified": True,
                "whatsapp_opt_in": user.get("whatsapp_opt_in", True)
            }
            
            # Get customer profile for additional data
            profile = await collections['customer_profiles'].find_one({"phone_number": user.get("phone_number")})
            
            if profile:
                # Update segments
                session["user_data"]["user_segments"] = profile.get("segments", [])
                
                # Update purchase patterns from profile
                if profile.get("buying_patterns"):
                    patterns = profile["buying_patterns"]
                    session["user_data"]["user_purchase_pattern"].update({
                        "average_order_value": profile.get("average_order_value", 0.0),
                        "preferred_categories": patterns.get("preferred_categories", []),
                        "preferred_price_range": patterns.get("preferred_price_range", {"min": 0, "max": 0}),
                        "price_sensitivity": profile.get("ai_insights", {}).get("price_sensitivity", "unknown")
                    })
                
                # Update style preferences
                if profile.get("style_preferences"):
                    prefs = profile["style_preferences"]
                    session["user_data"]["user_purchase_pattern"]["preferred_brands"] = prefs.get("favorite_brands", [])
                
                # Update behavioral patterns from AI insights
                if profile.get("ai_insights"):
                    insights = profile["ai_insights"]
                    session["user_data"]["user_behavioural_pattern"].update({
                        "shopping_persona": insights.get("shopping_persona", "unknown"),
                        "decision_making_style": insights.get("decision_making_style", "unknown")
                    })
                
                # Set profile status
                session["has_customer_profile"] = True
                
                logger.info(f"Loaded customer profile data for {user.get('phone_number')}")
            else:
                session["has_customer_profile"] = False
                logger.info(f"No customer profile found for {user.get('phone_number')}")
            
            # Set metadata
            session["session_metadata"]["user_id"] = str(user.get("_id", ""))
            session["session_metadata"]["profile_loaded"] = True
            session["session_metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
            
            return session
            
        except Exception as e:
            logger.error(f"Error loading user to session: {e}")
            # Return session as-is on error
            return session
    
    async def ensure_user_exists(self, phone_number: str) -> bool:
        """
        Ensure user exists in database, create if not
        
        Args:
            phone_number: User's phone number
            
        Returns:
            True if user exists or was created successfully
        """
        try:
            collections = await self._get_db_collections()
            customers = collections['customers']
            
            # Check if user exists
            user = await customers.find_one({"phone_number": phone_number})
            
            if not user:
                # Create new user
                await self._create_new_user(phone_number, collections)
                logger.info(f"Created new user for quick check: {phone_number}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error ensuring user exists: {e}")
            return False


# Singleton instance
_user_init_service = None

def get_user_initialization_service(session_manager: SessionManager) -> UserInitializationService:
    """Get singleton user initialization service"""
    global _user_init_service
    if _user_init_service is None:
        _user_init_service = UserInitializationService(session_manager)
    return _user_init_service