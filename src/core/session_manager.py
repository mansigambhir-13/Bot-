import json
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import redis.asyncio as redis
import structlog
import os


logger = structlog.get_logger()


class SessionManager:
    """Manages user sessions in Redis"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.ttl = 86400  # 24 hours
        self.prefix = "session:"
    
    async def get_session(self, phone_number: str, load_personalization: bool = False) -> Dict[str, Any]:
        """Get or create session for a user
        
        Args:
            phone_number: User's phone number
            load_personalization: Whether to load personalization data on new sessions
        """
        key = f"{self.prefix}{phone_number}"
        
        try:
            # Try to get existing session
            session_data = await self.redis.get(key)
            
            if session_data:
                session = json.loads(session_data)
                # Check if this is an old format session and migrate it
                if "user_data" not in session and "browsing_state" in session:
                    logger.info("Migrating old session format", phone=phone_number)
                    session = self._migrate_old_session(session, phone_number)
                    await self.save_session(phone_number, session)
                logger.debug("Retrieved session", phone=phone_number)
            else:
                # Create new session with MongoDB data
                session = await self._create_session_with_db_data(phone_number)
                await self.save_session(phone_number, session)
                logger.info("Created new session with DB data", phone=phone_number)
                
                # Load personalization if requested (only for new sessions)
                if load_personalization:
                    session = await self._load_personalization(phone_number, session)
            
            return session
            
        except Exception as e:
            logger.error("Session retrieval error", phone=phone_number, error=str(e))
            return self._create_new_session(phone_number)
    
    async def save_session(self, phone_number: str, session: Dict[str, Any]) -> bool:
        """Save session to Redis"""
        key = f"{self.prefix}{phone_number}"
        
        try:
            # Update timestamp
            session["last_updated"] = datetime.now(timezone.utc).isoformat()
            
            # Save with TTL
            await self.redis.setex(
                key,
                self.ttl,
                json.dumps(session)
            )
            
            logger.debug("Session saved", phone=phone_number)
            return True
            
        except Exception as e:
            logger.error("Session save error", phone=phone_number, error=str(e))
            return False
    
    async def update_session(self, phone_number: str, updates: Dict[str, Any]) -> bool:
        """Update specific fields in session"""
        try:
            # Get current session
            session = await self.get_session(phone_number)
            
            # Deep merge updates
            for key, value in updates.items():
                if isinstance(value, dict) and key in session and isinstance(session[key], dict):
                    session[key].update(value)
                else:
                    session[key] = value
            
            # Save updated session
            return await self.save_session(phone_number, session)
            
        except Exception as e:
            logger.error("Session update error", phone=phone_number, error=str(e))
            return False
    
    async def add_to_conversation_history(
        self, 
        phone_number: str, 
        role: str, 
        content: str
    ) -> bool:
        """Add message to conversation history"""
        try:
            session = await self.get_session(phone_number)
            
            message_entry = {
                "role": role,
                "content": content,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            # Add to new conversation_data structure
            if "conversation_data" in session:
                session["conversation_data"]["history"].append(message_entry)
                session["conversation_data"]["message_count"] += 1
                session["conversation_data"]["last_interaction"] = datetime.now(timezone.utc).isoformat()
                
                # Keep only last 20 messages
                if len(session["conversation_data"]["history"]) > 20:
                    session["conversation_data"]["history"] = session["conversation_data"]["history"][-20:]
            
            # Also add to legacy conversation_history for backward compatibility
            if "conversation_history" not in session:
                session["conversation_history"] = []
            
            session["conversation_history"].append(message_entry)
            
            # Keep only last 20 messages in legacy field too
            if len(session["conversation_history"]) > 20:
                session["conversation_history"] = session["conversation_history"][-20:]
            
            return await self.save_session(phone_number, session)
            
        except Exception as e:
            logger.error("History update error", phone=phone_number, error=str(e))
            return False
    
    async def clear_session(self, phone_number: str) -> bool:
        """Clear user session"""
        key = f"{self.prefix}{phone_number}"
        
        try:
            await self.redis.delete(key)
            logger.info("Session cleared", phone=phone_number)
            return True
            
        except Exception as e:
            logger.error("Session clear error", phone=phone_number, error=str(e))
            return False
    
    async def update_conversation_flow(self, phone_number: str, new_state: str) -> bool:
        """Update conversation flow state"""
        valid_states = [
            "initial",           # Just started conversation
            "browsing",          # Looking at catalog
            "item_selected",     # Chose specific item
            "awaiting_user_image", # Asked for user photo
            "image_uploaded",    # User sent photo
            "tryon_in_progress", # Processing virtual try-on
            "tryon_complete",    # Try-on result shown
            "ready_to_order",    # Collecting order details
            "order_complete",    # Order placed
            # Additional payment states
            "awaiting_payment",
            "payment_webhook_received",
            "payment_webhook_order_placement",
            "order_placed"
        ]
        
        if new_state not in valid_states:
            logger.warning(f"Invalid conversation flow state: {new_state}")
            return False
        
        try:
            # Update legacy field
            updates = {
                "conversation_flow_state": new_state,
                "last_state_update": datetime.now(timezone.utc).isoformat()
            }
            
            # Also update the fashion service state
            service_state = self._map_flow_state_to_service_state(new_state)
            
            session = await self.get_session(phone_number)
            if "fashion" in session:
                session["fashion"]["service_state"] = service_state
            
            # Update legacy fields
            for key, value in updates.items():
                session[key] = value
            
            logger.info(f"Updating conversation flow", 
                       phone=phone_number, 
                       new_state=new_state,
                       service_state=service_state)
            
            return await self.save_session(phone_number, session)
            
        except Exception as e:
            logger.error("Flow state update error", 
                        phone=phone_number, 
                        state=new_state, 
                        error=str(e))
            return False
    
    async def get_conversation_flow_state(self, phone_number: str) -> str:
        """Get current conversation flow state"""
        try:
            session = await self.get_session(phone_number)
            return session.get("conversation_flow_state", "initial")
        except Exception as e:
            logger.error("Flow state retrieval error", phone=phone_number, error=str(e))
            return "initial"
    
    async def store_selected_item(self, phone_number: str, item_data: Dict[str, Any]) -> bool:
        """Store selected item with complete details"""
        try:
            # Update in new structure
            fashion_updates = {
                "selected_product_data": item_data,
                "service_state": "product_selected",
                "browsing_state": {
                    "selected_item": item_data
                }
            }
            
            await self.update_service_data(phone_number, "fashion", fashion_updates)
            
            # Update legacy fields
            updates = {
                "browsing_state": {
                    "selected_item": item_data
                },
                "conversation_flow_state": "item_selected"
            }
            
            logger.info("Storing selected item", 
                       phone=phone_number, 
                       sku=item_data.get("sku"),
                       name=item_data.get("name"))
            
            return await self.update_session(phone_number, updates)
            
        except Exception as e:
            logger.error("Selected item storage error", phone=phone_number, error=str(e))
            return False
    
    async def store_user_image(self, phone_number: str, image_url: str) -> bool:
        """Store user image URL and update state"""
        try:
            # Update in new structure
            fashion_updates = {
                "try_on_data": {
                    "user_image_url": image_url
                },
                "service_state": "try_on_requested",
                "tryon_state": {
                    "user_image_uploaded": True,
                    "user_image_url": image_url,
                    "awaiting_user_image": False
                }
            }
            
            await self.update_service_data(phone_number, "fashion", fashion_updates)
            
            # Update legacy fields
            updates = {
                "tryon_state": {
                    "user_image_uploaded": True,
                    "user_image_url": image_url,
                    "awaiting_user_image": False
                },
                "conversation_flow_state": "image_uploaded"
            }
            
            logger.info("Storing user image", phone=phone_number, url=image_url)
            
            return await self.update_session(phone_number, updates)
            
        except Exception as e:
            logger.error("User image storage error", phone=phone_number, error=str(e))
            return False
    
    def _create_new_session(self, phone_number: str) -> Dict[str, Any]:
        """Create a new session structure with comprehensive user-centric schema"""
        current_time = datetime.now(timezone.utc).isoformat()
        
        return {
            "user_data": {
                "user_info": {
                    "phone_number": phone_number,
                    "name": "",  # Will be populated from database or user input
                    "email": "",
                    "location": "",  # Will be populated from database or user input
                    "created_at": current_time,
                    "last_updated": current_time
                },
                "user_physical_profile": {
                    "height": "",
                    "weight": "",
                    "body_type": "",
                    "skin_tone": "",
                    "skin_type": "",
                    "hair_type": "",
                    "face_shape": "",
                    "measurements": {}
                },
                "user_purchase_pattern": {
                    "preferred_brands": [],
                    "price_range": {"min": 0, "max": 0},
                    "frequent_categories": [],
                    "purchase_frequency": "",
                    "total_purchases": 0,
                    "lifetime_value": 0
                },
                "user_behavioural_pattern": {
                    "browsing_habits": [],
                    "decision_time": "",
                    "preferred_communication": "",
                    "engagement_level": "",
                    "response_patterns": {}
                },
                "user_life_events": {
                    "birthdate": "",
                    "anniversaries": [],
                    "special_occasions": [],
                    "upcoming_events": []
                },
                "user_product_feedback": {
                    "ratings": {},
                    "reviews": [],
                    "returns": [],
                    "satisfaction_score": 0
                },
                "user_active_services": ["fashion"]  # Default to fashion service
            },
            "fashion": {
                "product_list": [],
                "selected_product_data": {},
                "service_state": "initial",
                "browsing_history": [],
                "try_on_data": {
                    "user_image_url": "",
                    "try_on_results": []
                },
                "cart_items": [],
                # Legacy compatibility fields
                "browsing_state": {
                    "current_category": None,
                    "viewed_items": [],
                    "selected_item": None,
                    "last_shown_items": []
                },
                "tryon_state": {
                    "user_image_uploaded": False,
                    "user_image_url": None,
                    "pending_tryon": False,
                    "last_tryon_result": None,
                    "awaiting_user_image": False
                },
                "order_state": {
                    "selected_items": [],
                    "ready_to_order": False,
                    "delivery_address": "",  # Will be populated from user data
                    "contact_info": {
                        "name": "",  # Will be populated from user data
                        "phone": phone_number,
                        "address": ""  # Will be populated from user data
                    }
                }
            },
            "beauty": {
                "product_list": [],
                "selected_product_data": {},
                "service_state": "initial",
                "consultation_data": {
                    "skin_concerns": [],
                    "preferences": {},
                    "consultation_type": ""
                },
                "face_analysis": {
                    "image_url": "",
                    "analysis_results": {},
                    "timestamp": ""
                },
                "recommendations": []
            },
            "service_support": {
                "issue": {
                    "ticket_id": "",
                    "description": "",
                    "category": "",
                    "created_at": ""
                },
                "product": {
                    "order_id": "",
                    "product_sku": "",
                    "issue_type": ""
                },
                "support_status": "none"
            },
            "conversation_data": {
                "history": [],
                "context_summary": "",
                "last_interaction": current_time,
                "message_count": 0
            },
            # Legacy compatibility fields at root level
            "phone_number": phone_number,
            "conversation_flow_state": "initial",
            "user_details": {
                "name": "",  # Will be populated from user data
                "id": None,
                "address": ""  # Will be populated from user data
            },
            "conversation_history": [],
            "created_at": current_time,
            "last_updated": current_time
        }
    
    def _migrate_old_session(self, old_session: Dict[str, Any], phone_number: str) -> Dict[str, Any]:
        """Migrate old session format to new comprehensive schema"""
        # Create new session structure
        new_session = self._create_new_session(phone_number)
        
        # Migrate user data
        if "user_details" in old_session:
            user_details = old_session["user_details"]
            new_session["user_data"]["user_info"]["name"] = user_details.get("name", "Yathrath")
            new_session["user_data"]["user_info"]["location"] = user_details.get("address", "Delhi")
        
        # Migrate fashion service data
        if "browsing_state" in old_session:
            new_session["fashion"]["browsing_state"] = old_session["browsing_state"]
            
        if "tryon_state" in old_session:
            new_session["fashion"]["tryon_state"] = old_session["tryon_state"]
            # Also migrate to new structure
            if old_session["tryon_state"].get("user_image_url"):
                new_session["fashion"]["try_on_data"]["user_image_url"] = old_session["tryon_state"]["user_image_url"]
                
        if "order_state" in old_session:
            new_session["fashion"]["order_state"] = old_session["order_state"]
            # Also migrate cart items
            if old_session["order_state"].get("selected_items"):
                new_session["fashion"]["cart_items"] = old_session["order_state"]["selected_items"]
        
        # Migrate conversation data
        if "conversation_history" in old_session:
            new_session["conversation_data"]["history"] = old_session["conversation_history"]
            new_session["conversation_data"]["message_count"] = len(old_session["conversation_history"])
            # Keep legacy field for compatibility
            new_session["conversation_history"] = old_session["conversation_history"]
        
        # Migrate flow state
        if "conversation_flow_state" in old_session:
            flow_state = old_session["conversation_flow_state"]
            new_session["conversation_flow_state"] = flow_state
            # Map to service state
            new_session["fashion"]["service_state"] = self._map_flow_state_to_service_state(flow_state)
        
        # Preserve timestamps
        if "created_at" in old_session:
            new_session["created_at"] = old_session["created_at"]
            new_session["user_data"]["user_info"]["created_at"] = old_session["created_at"]
            
        if "last_updated" in old_session:
            new_session["last_updated"] = old_session["last_updated"]
            new_session["user_data"]["user_info"]["last_updated"] = old_session["last_updated"]
        
        # Copy any additional fields not handled above
        for key, value in old_session.items():
            if key not in ["user_details", "browsing_state", "tryon_state", "order_state", 
                          "conversation_history", "conversation_flow_state", "created_at", 
                          "last_updated", "phone_number"]:
                new_session[key] = value
        
        logger.info("Session migration completed", phone=phone_number)
        return new_session
    
    def _map_flow_state_to_service_state(self, flow_state: str) -> str:
        """Map old conversation flow states to new service states"""
        state_mapping = {
            "initial": "initial",
            "browsing": "product_browsing",
            "item_selected": "product_selected",
            "awaiting_user_image": "try_on_requested",
            "image_uploaded": "try_on_requested",
            "tryon_in_progress": "try_on_requested",
            "tryon_complete": "product_selected",
            "ready_to_order": "order_placement",
            "order_complete": "order_placed",
            "awaiting_payment": "order_placement",
            "payment_webhook_received": "order_placement",
            "payment_webhook_order_placement": "order_placement",
            "order_placed": "order_placed"
        }
        return state_mapping.get(flow_state, "initial")
    
    # New service management methods
    async def add_active_service(self, phone_number: str, service_name: str) -> bool:
        """Add a service to user's active services"""
        try:
            session = await self.get_session(phone_number)
            
            if "user_data" in session:
                if service_name not in session["user_data"]["user_active_services"]:
                    session["user_data"]["user_active_services"].append(service_name)
                    return await self.save_session(phone_number, session)
            
            return True
            
        except Exception as e:
            logger.error("Add service error", phone=phone_number, service=service_name, error=str(e))
            return False
    
    async def remove_active_service(self, phone_number: str, service_name: str) -> bool:
        """Remove a service from user's active services"""
        try:
            session = await self.get_session(phone_number)
            
            if "user_data" in session:
                if service_name in session["user_data"]["user_active_services"]:
                    session["user_data"]["user_active_services"].remove(service_name)
                    return await self.save_session(phone_number, session)
            
            return True
            
        except Exception as e:
            logger.error("Remove service error", phone=phone_number, service=service_name, error=str(e))
            return False
    
    async def get_service_data(self, phone_number: str, service_name: str) -> Dict[str, Any]:
        """Get data for a specific service"""
        try:
            session = await self.get_session(phone_number)
            return session.get(service_name, {})
            
        except Exception as e:
            logger.error("Get service data error", phone=phone_number, service=service_name, error=str(e))
            return {}
    
    async def update_service_data(self, phone_number: str, service_name: str, updates: Dict[str, Any]) -> bool:
        """Update data for a specific service"""
        try:
            session = await self.get_session(phone_number)
            
            # Ensure service exists in session
            if service_name not in session:
                session[service_name] = {}
            
            # Deep merge updates
            for key, value in updates.items():
                if isinstance(value, dict) and key in session[service_name] and isinstance(session[service_name][key], dict):
                    session[service_name][key].update(value)
                else:
                    session[service_name][key] = value
            
            return await self.save_session(phone_number, session)
            
        except Exception as e:
            logger.error("Update service data error", phone=phone_number, service=service_name, error=str(e))
            return False
    
    async def get_service_state(self, phone_number: str, service_name: str) -> str:
        """Get current state for a specific service"""
        try:
            service_data = await self.get_service_data(phone_number, service_name)
            return service_data.get("service_state", "initial")
            
        except Exception as e:
            logger.error("Get service state error", phone=phone_number, service=service_name, error=str(e))
            return "initial"
    
    async def update_service_state(self, phone_number: str, service_name: str, new_state: str) -> bool:
        """Update state for a specific service"""
        return await self.update_service_data(phone_number, service_name, {"service_state": new_state})
    
    async def get_user_profile(self, phone_number: str, profile_type: str) -> Dict[str, Any]:
        """Get specific user profile data"""
        try:
            session = await self.get_session(phone_number)
            
            if "user_data" in session and profile_type in session["user_data"]:
                return session["user_data"][profile_type]
            
            return {}
            
        except Exception as e:
            logger.error("Get user profile error", phone=phone_number, profile_type=profile_type, error=str(e))
            return {}
    
    async def update_user_profile(self, phone_number: str, profile_type: str, profile_data: Dict[str, Any]) -> bool:
        """Update specific user profile data"""
        try:
            session = await self.get_session(phone_number)
            
            if "user_data" in session:
                if profile_type not in session["user_data"]:
                    session["user_data"][profile_type] = {}
                
                # Update profile data
                session["user_data"][profile_type].update(profile_data)
                return await self.save_session(phone_number, session)
            
            return False
            
        except Exception as e:
            logger.error("Update user profile error", phone=phone_number, profile_type=profile_type, error=str(e))
            return False
    
    # Beauty-specific methods
    async def store_beauty_consultation(self, phone_number: str, consultation_data: Dict[str, Any]) -> bool:
        """Store beauty consultation data"""
        updates = {
            "consultation_data": consultation_data,
            "service_state": "consultation_active"
        }
        return await self.update_service_data(phone_number, "beauty", updates)
    
    async def store_face_analysis(self, phone_number: str, analysis_data: Dict[str, Any]) -> bool:
        """Store face analysis results"""
        updates = {
            "face_analysis": {
                "image_url": analysis_data.get("image_url", ""),
                "analysis_results": analysis_data.get("results", {}),
                "timestamp": datetime.now(timezone.utc).isoformat()
            },
            "service_state": "face_analyzed"
        }
        # Also update user physical profile with face data
        await self.update_user_profile(phone_number, "user_physical_profile", {
            "face_shape": analysis_data.get("results", {}).get("face_shape", ""),
            "skin_tone": analysis_data.get("results", {}).get("skin_tone", ""),
            "skin_type": analysis_data.get("results", {}).get("skin_type", "")
        })
        return await self.update_service_data(phone_number, "beauty", updates)
    
    async def _create_session_with_db_data(self, phone_number: str) -> Dict[str, Any]:
        """Create new session with data loaded from MongoDB"""
        try:
            logger.info(f"Creating session with DB data for {phone_number}")
            
            # First create base session structure
            session = self._create_new_session(phone_number)
            
            # Import data loader and schema mapper
            from ..services.mongodb_data_loader import get_mongodb_loader
            from .schema_mapping import get_schema_mapper
            
            # Load data from MongoDB
            loader = get_mongodb_loader()
            user, profile = await loader.load_all_user_data(phone_number)
            
            if user or profile:
                logger.info(f"Found MongoDB data for {phone_number}")
                
                # Format MongoDB data for session
                db_data = loader.format_for_session(user, profile)
                mapper = get_schema_mapper()
                
                # Apply MongoDB data to session using schema mappings
                for db_key, session_value in db_data.items():
                    # Map each field from MongoDB format to session format
                    if db_key == "user_info" and session_value:
                        for field, value in session_value.items():
                            if value:  # Only update non-empty values
                                session["user_data"]["user_info"][field] = value
                                # Also update legacy fields
                                if field == "name":
                                    session["user_details"]["name"] = value
                                    session["fashion"]["order_state"]["contact_info"]["name"] = value
                                elif field == "location":
                                    session["user_details"]["address"] = value
                                    session["fashion"]["order_state"]["delivery_address"] = value
                                    session["fashion"]["order_state"]["contact_info"]["address"] = value
                    
                    elif db_key == "user_physical_profile" and session_value:
                        session["user_data"]["user_physical_profile"].update(session_value)
                    
                    elif db_key == "user_purchase_pattern" and session_value:
                        session["user_data"]["user_purchase_pattern"].update(session_value)
                    
                    elif db_key == "user_segments" and session_value:
                        session["user_data"]["user_segments"] = session_value
                    
                    elif db_key == "loyalty_metrics" and session_value:
                        session["user_data"]["loyalty_metrics"] = session_value
                    
                    elif db_key == "style_preferences" and session_value:
                        # Store in user behavioral pattern
                        if session_value.get("preferred_colors"):
                            session["user_data"]["user_behavioural_pattern"]["color_preferences"] = session_value["preferred_colors"]
                        if session_value.get("style_types"):
                            session["user_data"]["user_behavioural_pattern"]["style_preference"] = ", ".join(session_value["style_types"])
                        if session_value.get("favorite_brands"):
                            session["user_data"]["user_purchase_pattern"]["preferred_brands"] = session_value["favorite_brands"]
                    
                    elif db_key == "buying_patterns" and session_value:
                        if session_value.get("average_order_value"):
                            session["user_data"]["user_purchase_pattern"]["average_order_value"] = session_value["average_order_value"]
                        if session_value.get("preferred_price_range"):
                            session["user_data"]["user_purchase_pattern"]["price_range"] = session_value["preferred_price_range"]
                        if session_value.get("purchase_frequency"):
                            session["user_data"]["user_purchase_pattern"]["purchase_frequency"] = session_value["purchase_frequency"]
                        if session_value.get("preferred_categories"):
                            session["user_data"]["user_purchase_pattern"]["frequent_categories"] = session_value["preferred_categories"]
                    
                    elif db_key == "ai_insights" and session_value:
                        if session_value.get("price_sensitivity"):
                            session["user_data"]["user_behavioural_pattern"]["price_sensitivity"] = session_value["price_sensitivity"]
                        if session_value.get("decision_making_style"):
                            session["user_data"]["user_behavioural_pattern"]["decision_style"] = session_value["decision_making_style"]
                    
                    elif db_key == "communication_preferences" and session_value:
                        session["user_data"]["user_preferences"] = {
                            "language": session_value.get("preferred_language", "en"),
                            "message_frequency": session_value.get("message_frequency", "medium"),
                            "communication_times": session_value.get("preferred_times", [])
                        }
                    
                    elif db_key == "addresses" and session_value:
                        session["user_data"]["addresses"] = session_value
                
                # Mark that DB data was loaded
                session["db_data_loaded"] = True
                session["db_load_timestamp"] = datetime.now(timezone.utc).isoformat()
                
                logger.info(f"Successfully loaded DB data into session for {phone_number}")
            else:
                logger.info(f"No DB data found for {phone_number}, created new session")
            
            return session
            
        except Exception as e:
            logger.error(f"Error creating session with DB data: {e}", exc_info=True)
            # Fallback to regular session creation
            return self._create_new_session(phone_number)
    
    async def get_or_create_session(self, phone_number: str) -> Dict[str, Any]:
        """Get or create session (alias for get_session with personalization)"""
        return await self.get_session(phone_number, load_personalization=True)
    
    async def get_session_with_personalization(self, phone_number: str) -> Dict[str, Any]:
        """Get session with personalization data loaded"""
        try:
            logger.debug(f"Getting session with personalization for {phone_number}")
            
            # Get base session
            session = await self.get_session(phone_number)
            
            # Check if personalization is enabled
            if os.getenv("PERSONALIZATION_ENABLED", "true").lower() != "true":
                logger.debug("Personalization is disabled")
                return session
            
            # Check if personalization already loaded recently
            if session.get("personalization_loaded"):
                loaded_time = session.get("personalization_timestamp")
                if loaded_time:
                    try:
                        loaded_dt = datetime.fromisoformat(loaded_time.replace("Z", "+00:00"))
                        if (datetime.now(timezone.utc) - loaded_dt).seconds < 300:  # 5 minutes
                            logger.debug(f"Personalization already loaded for {phone_number}")
                            return session
                    except:
                        pass
            
            logger.info(f"Loading personalization data for {phone_number}")
            
            import time
            start_time = time.time()
            
            # Initialize personalization service
            from src.services.personalization_service import PersonalizationService
            personalization_service = PersonalizationService(self)
            
            init_time = time.time() - start_time
            logger.info(f"PersonalizationService init took {init_time:.3f}s")
            
            # Load personalization data
            load_start = time.time()
            session = await personalization_service.load_personalization_to_session(
                phone_number, session
            )
            load_time = time.time() - load_start
            logger.info(f"load_personalization_to_session took {load_time:.3f}s")
            
            # Save updated session
            save_start = time.time()
            await self.save_session(phone_number, session)
            save_time = time.time() - save_start
            logger.info(f"save_session took {save_time:.3f}s")
            
            total_time = time.time() - start_time
            logger.info(f"Total _load_personalization took {total_time:.3f}s")
            
            return session
            
        except Exception as e:
            logger.error(f"Error loading personalization: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return await self.get_session(phone_number)
    
    async def update_conversation_with_personalization(
        self,
        phone_number: str,
        user_message: str,
        bot_response: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Update conversation history and extract personalization data"""
        import time
        start_time = time.time()
        
        try:
            # Track conversation history update time
            conv_start = time.time()
            
            # Add to conversation history
            success = await self.add_to_conversation_history(
                phone_number, "user", user_message
            )
            
            if success and bot_response:
                success = await self.add_to_conversation_history(
                    phone_number, "assistant", bot_response
                )
            
            conv_time = time.time() - conv_start
            logger.debug(f"Conversation history update took {conv_time:.3f}s for {phone_number}")
            
            # Process for personalization if enabled
            if os.getenv("PERSONALIZATION_ENABLED", "true").lower() == "true":
                personalization_start = time.time()
                logger.debug(f"Starting personalization processing for {phone_number}")
                
                from src.services.personalization_service import PersonalizationService
                personalization_service = PersonalizationService(self)
                
                await personalization_service.process_conversation(
                    phone_number=phone_number,
                    user_message=user_message,
                    bot_response=bot_response,
                    metadata=metadata
                )
                
                personalization_time = time.time() - personalization_start
                logger.info(f"Personalization processing took {personalization_time:.3f}s for {phone_number}")
            else:
                logger.debug("Personalization is disabled, skipping")
            
            total_time = time.time() - start_time
            logger.info(f"update_conversation_with_personalization total time: {total_time:.3f}s for {phone_number}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error updating conversation with personalization: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False