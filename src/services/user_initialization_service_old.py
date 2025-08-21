"""
User Initialization Service
Handles automatic user creation and session initialization when a new user messages
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone

from src.models.database import init_db
# Models are deprecated - using direct MongoDB access
# from src.models.customer_profile import CustomerProfile
from motor.motor_asyncio import AsyncIOMotorClient
import os
from src.core.session_manager import SessionManager

logger = logging.getLogger(__name__)


class UserInitializationService:
    """Service to handle user initialization and session setup"""
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
        self._initialized_db = False
    
    async def ensure_db_initialized(self):
        """Ensure database is initialized"""
        if not self._initialized_db:
            try:
                await init_db()
                self._initialized_db = True
                logger.info("Database initialized for user initialization service")
            except Exception as e:
                logger.error(f"Failed to initialize database: {e}")
    
    async def initialize_user_session(self, phone_number: str) -> Dict[str, Any]:
        """
        Initialize or retrieve user session when a new message arrives
        
        Flow:
        1. Check if session exists in Redis
        2. If session exists and is initialized, return it
        3. If no session or not initialized, check if user exists in DB
        4. If user doesn't exist, create user and profile
        5. Load user data into session
        6. Save session to Redis
        
        Args:
            phone_number: User's WhatsApp phone number
            
        Returns:
            Session data dictionary
        """
        try:
            # Ensure DB is initialized
            await self.ensure_db_initialized()
            
            logger.info(f"Initializing session for user: {phone_number}")
            
            # Step 1: Check if session already exists in Redis
            existing_session = await self.session_manager.get_session(phone_number)
            
            # Check if it's a properly initialized session (not just default)
            if existing_session and existing_session.get("user_initialized", False):
                logger.info(f"Session already initialized for {phone_number}")
                return existing_session
            
            # Step 2: Check if user exists in database
            user = await User.find_one(User.phone_number == phone_number)
            
            if user:
                logger.info(f"User found in database: {phone_number}")
                # Load user data into session
                session = await self._load_user_to_session(user, existing_session)
            else:
                logger.info(f"New user detected: {phone_number}")
                # Create new user and profile
                user = await self._create_new_user(phone_number)
                session = await self._load_user_to_session(user, existing_session)
            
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
    
    async def _create_new_user(self, phone_number: str) -> User:
        """
        Create a new user and customer profile
        
        Args:
            phone_number: User's phone number
            
        Returns:
            Created User object
        """
        try:
            # Create user with default values
            user = User(
                phone_number=phone_number,
                name=None,  # Will be updated when user provides name
                email=None,
                personal_info={
                    "full_name": None,
                    "age_group": None,
                    "occupation": None,
                    "location": None,
                    "gender": None
                },
                addresses=[],
                preferences={},
                is_active=True,
                whatsapp_opt_in=True,
                created_at=datetime.now(timezone.utc),
                last_active=datetime.now(timezone.utc),
                first_purchase_date=None,
                total_orders=0,
                total_spent=0.0,
                mem0_user_id=phone_number,
                has_profile=True
            )
            
            # Save user
            await user.save()
            logger.info(f"Created new user: {phone_number}")
            
            # Create customer profile
            profile = CustomerProfile(
                user=user,
                phone_number=phone_number,
                style_preferences={
                    "preferred_colors": [],
                    "favorite_brands": [],
                    "preferred_sizes": {},
                    "style_types": [],
                    "fabric_preferences": [],
                    "occasion_preferences": []
                },
                buying_patterns={
                    "average_order_value": 0.0,
                    "preferred_price_range": {"min": 0, "max": 0},
                    "purchase_frequency": None,
                    "seasonal_patterns": [],
                    "preferred_categories": [],
                    "budget_consciousness": None
                },
                segments=["new"],
                communication={
                    "preferred_language": "en",
                    "message_frequency_preference": "medium",
                    "preferred_communication_times": [],
                    "opt_in_promotions": True,
                    "last_interaction": datetime.now(timezone.utc).isoformat()
                },
                ai_insights={
                    "personality_traits": [],
                    "shopping_motivations": [],
                    "brand_affinities": [],
                    "price_sensitivity": None,
                    "decision_making_style": None,
                    "loyalty_score": 0.0,
                    "churn_risk": "low",
                    "lifetime_value_prediction": 0.0
                },
                interaction_summary={
                    "total_conversations": 1,
                    "total_images_shared": 0,
                    "common_queries": [],
                    "favorite_products": [],
                    "wishlist_items": [],
                    "abandoned_carts": []
                },
                tryon_history={
                    "total_tryons": 0,
                    "favorite_tryon_items": [],
                    "tryon_conversion_rate": 0.0
                },
                feedback={
                    "satisfaction_score": None,
                    "nps_score": None,
                    "product_reviews": [],
                    "service_feedback": []
                },
                mem0_sync={
                    "last_sync": None,
                    "memories_count": 0,
                    "last_memory_id": None,
                    "sync_status": "pending"
                }
            )
            
            # Save profile
            await profile.save()
            logger.info(f"Created customer profile for: {phone_number}")
            
            return user
            
        except Exception as e:
            logger.error(f"Error creating new user: {e}")
            raise
    
    async def _load_user_to_session(
        self, 
        user: User, 
        existing_session: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Load user data from database into session
        
        Args:
            user: User object from database
            existing_session: Existing session data if any
            
        Returns:
            Updated session dictionary
        """
        try:
            # Start with existing session or create new one
            if existing_session:
                session = existing_session
            else:
                session = self.session_manager._create_new_session(user.phone_number)
            
            # Update user_data section with actual data
            session["user_data"]["user_info"].update({
                "phone_number": user.phone_number,
                "name": user.name or "",  # Empty string if no name
                "email": user.email or "",
                "location": user.personal_info.get("location", ""),
                "created_at": user.created_at.isoformat() if user.created_at else datetime.now(timezone.utc).isoformat(),
                "last_updated": user.last_active.isoformat() if user.last_active else datetime.now(timezone.utc).isoformat()
            })
            
            # Update personal profile
            if user.personal_info:
                session["user_data"]["user_physical_profile"].update({
                    "height": user.personal_info.get("height", ""),
                    "weight": user.personal_info.get("weight", ""),
                    "body_type": user.personal_info.get("body_type", ""),
                    "skin_tone": user.personal_info.get("skin_tone", ""),
                    "skin_type": user.personal_info.get("skin_type", ""),
                    "hair_type": user.personal_info.get("hair_type", ""),
                    "face_shape": user.personal_info.get("face_shape", "")
                })
            
            # Update purchase patterns if available
            if user.total_orders > 0:
                session["user_data"]["user_purchase_pattern"].update({
                    "total_purchases": user.total_orders,
                    "lifetime_value": user.total_spent
                })
            
            # Load customer profile if exists
            profile = await CustomerProfile.find_one(CustomerProfile.phone_number == user.phone_number)
            
            if profile:
                # Update with profile data
                session["user_data"]["user_active_services"] = ["fashion"]  # Default for now
                
                # Add style preferences
                if profile.style_preferences:
                    session["user_data"]["user_purchase_pattern"]["preferred_brands"] = profile.style_preferences.get("favorite_brands", [])
                    session["user_data"]["user_purchase_pattern"]["frequent_categories"] = profile.style_preferences.get("style_types", [])
                
                # Add behavioral patterns
                if profile.ai_insights:
                    session["user_data"]["user_behavioural_pattern"].update({
                        "engagement_level": "high" if profile.ai_insights.get("loyalty_score", 0) > 5 else "medium",
                        "decision_time": profile.buying_patterns.get("decision_speed", "")
                    })
                
                # Store segment info for quick access
                session["user_segments"] = profile.segments
                session["user_persona"] = profile.ai_insights.get("persona", "new_user")
            
            # Update legacy fields with actual data or empty strings
            session["user_details"] = {
                "name": user.name or "",
                "id": str(user.id) if hasattr(user, 'id') else None,
                "address": ""  # Will be populated from addresses if available
            }
            
            # Set fashion order state with actual address if available
            if user.addresses:
                default_address = next((addr for addr in user.addresses if addr.get("is_default")), user.addresses[0])
                address_string = f"{default_address['line1']}, {default_address['city']}"
                
                session["fashion"]["order_state"]["delivery_address"] = address_string
                session["fashion"]["order_state"]["contact_info"].update({
                    "name": user.name or "",
                    "phone": user.phone_number,
                    "address": address_string
                })
                session["user_details"]["address"] = address_string
            else:
                # Empty values if no address
                session["fashion"]["order_state"]["delivery_address"] = ""
                session["fashion"]["order_state"]["contact_info"].update({
                    "name": user.name or "",
                    "phone": user.phone_number,
                    "address": ""
                })
            
            logger.info(f"Loaded user data into session for {user.phone_number}")
            return session
            
        except Exception as e:
            logger.error(f"Error loading user to session: {e}")
            return existing_session or self.session_manager._create_new_session(user.phone_number)
    
    async def update_user_info(
        self, 
        phone_number: str, 
        updates: Dict[str, Any]
    ) -> bool:
        """
        Update user information in database and session
        
        Args:
            phone_number: User's phone number
            updates: Dictionary of fields to update
            
        Returns:
            Success status
        """
        try:
            # Update in database
            user = await User.find_one(User.phone_number == phone_number)
            if not user:
                logger.warning(f"User not found for update: {phone_number}")
                return False
            
            # Update fields
            for key, value in updates.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            
            # Update last_active
            user.last_active = datetime.now(timezone.utc)
            
            # Save changes
            await user.save()
            
            # Update session
            session = await self.session_manager.get_session(phone_number)
            if session:
                # Reload user data into session
                updated_session = await self._load_user_to_session(user, session)
                await self.session_manager.save_session(phone_number, updated_session)
            
            logger.info(f"Updated user info for {phone_number}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating user info: {e}")
            return False