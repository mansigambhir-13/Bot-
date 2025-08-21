"""
Personalization Service for managing user personalization
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
import asyncio
import os

from src.memory.mem0_manager import mem0_manager
from src.core.session_manager import SessionManager
from .mem0_mongodb_sync import get_sync_service

logger = logging.getLogger(__name__)


class PersonalizationService:
    """Service to manage user personalization and recommendations"""
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
        self.mem0_manager = mem0_manager
        self.sync_service = get_sync_service()
        self._update_cache = {}  # Cache to prevent too frequent updates
        self._cache_ttl = 300  # 5 minutes
        self._sync_task = None  # Background sync task
    
    async def process_conversation(
        self,
        phone_number: str,
        user_message: str,
        bot_response: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Process conversation for personalization - all extraction done by Mem0"""
        import time
        total_start = time.time()
        
        try:
            # Normalize phone number to ensure it has + prefix
            from src.services.message_service import MessageService
            normalized_phone = MessageService.normalize_phone_number(phone_number)
            
            logger.debug(f"Processing conversation for personalization - user: {normalized_phone}")
            
            # Store conversation in Mem0 - let custom prompts handle all extraction
            mem0_start = time.time()
            memory_id = await self.mem0_manager.add_conversation_memory(
                user_id=normalized_phone,
                user_message=user_message,
                bot_response=bot_response,
                metadata=metadata or {}
            )
            mem0_time = time.time() - mem0_start
            logger.info(f"Mem0 conversation storage and extraction took {mem0_time:.3f}s")
            
            if memory_id:
                logger.info(f"Conversation stored with memory ID: {memory_id}")
                
                # Trigger real-time MongoDB sync with the new memory
                try:
                    sync_start = time.time()
                    sync_result = await self.sync_service.real_time_update(
                        phone_number=normalized_phone,
                        new_memory=f"{user_message} | {bot_response}",
                        memory_type="conversation"
                    )
                    sync_time = time.time() - sync_start
                    logger.info(f"MongoDB sync took {sync_time:.3f}s - Result: {sync_result.get('status')}")
                except Exception as e:
                    logger.error(f"Error in real-time MongoDB sync: {e}")
            
            # Analyze and update behavioral patterns periodically
            if self._should_update_patterns(normalized_phone):
                pattern_start = time.time()
                logger.debug(f"Updating behavioral patterns for user {normalized_phone}")
                await self._update_behavioral_patterns(normalized_phone)
                pattern_time = time.time() - pattern_start
                logger.debug(f"Behavioral patterns update took {pattern_time:.3f}s")
                
                # Trigger full sync if needed
                try:
                    full_sync_result = await self.sync_service.sync_user_memories(normalized_phone)
                    logger.info(f"Full MongoDB sync result: {full_sync_result}")
                except Exception as e:
                    logger.error(f"Error in full MongoDB sync: {e}")
            
            total_time = time.time() - total_start
            logger.info(f"Total personalization processing time: {total_time:.3f}s for {normalized_phone}")
            
        except Exception as e:
            logger.error(f"Error processing conversation for personalization: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    async def get_personalized_context(
        self,
        phone_number: str,
        current_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get personalized context for user"""
        try:
            import time
            from src.services.message_service import MessageService
            
            # Normalize phone number
            normalized_phone = MessageService.normalize_phone_number(phone_number)
            
            # Get context from Mem0
            context_start = time.time()
            context = await self.mem0_manager.get_user_context(
                user_id=normalized_phone,
                query=current_query,
                limit=20
            )
            context_time = time.time() - context_start
            logger.info(f"get_user_context took {context_time:.3f}s")
            
            # Get personalization summary (pass existing context to avoid duplicate calls)
            summary_start = time.time()
            summary = await self.mem0_manager.get_personalization_summary(normalized_phone, context)
            summary_time = time.time() - summary_start
            logger.info(f"get_personalization_summary took {summary_time:.3f}s")
            
            # Generate recommendations
            rec_start = time.time()
            recommendations = await self._generate_recommendations(normalized_phone, context)
            rec_time = time.time() - rec_start
            logger.info(f"_generate_recommendations took {rec_time:.3f}s")
            
            # Combine into actionable context
            personalized_context = {
                "user_id": normalized_phone,
                "preferences": context.get("preferences", {}),
                "behavioral_patterns": context.get("behavioral_patterns", {}),
                "personalization_ready": context.get("personalization_ready", False),
                "summary": summary,
                "recommendations": recommendations
            }
            
            return personalized_context
            
        except Exception as e:
            logger.error(f"Error getting personalized context: {e}")
            return self._empty_personalized_context(phone_number)
    
    async def load_personalization_to_session(
        self,
        phone_number: str,
        session: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Load personalization data into session"""
        try:
            import time
            
            # Get personalized context
            context_start = time.time()
            context = await self.get_personalized_context(phone_number)
            context_time = time.time() - context_start
            logger.info(f"get_personalized_context (in load) took {context_time:.3f}s")
            
            # Update session with personalization data
            if context["personalization_ready"]:
                # Update user profile data
                if "user_data" in session:
                    # Update purchase patterns
                    if "product_preferences" in context["preferences"]:
                        prefs = context["preferences"]["product_preferences"]
                        session["user_data"]["user_purchase_pattern"].update({
                            "preferred_categories": prefs.get("categories", []),
                            "price_range": prefs.get("price_range", {}),
                            "preferred_brands": prefs.get("brands", [])
                        })
                    
                    # Update behavioral patterns
                    if context["behavioral_patterns"]:
                        session["user_data"]["user_behavioural_pattern"].update(
                            context["behavioral_patterns"]
                        )
                    
                    # Update physical profile if available
                    if "physical_profile" in context["preferences"]:
                        session["user_data"]["user_physical_profile"].update(
                            context["preferences"]["physical_profile"]
                        )
                
                # Add personalization metadata
                session["personalization_loaded"] = True
                session["personalization_timestamp"] = datetime.now(timezone.utc).isoformat()
                session["personalization_summary"] = context["summary"]
                
                logger.info(f"Loaded personalization for user {phone_number}")
            
            return session
            
        except Exception as e:
            logger.error(f"Error loading personalization to session: {e}")
            return session
    
    async def handle_product_interaction(
        self,
        phone_number: str,
        product_info: Dict[str, Any],
        interaction_type: str,
        user_message: str
    ) -> None:
        """Handle user interaction with a product - let Mem0 extract insights"""
        try:
            from src.services.message_service import MessageService
            normalized_phone = MessageService.normalize_phone_number(phone_number)
            
            # Create a contextual message for Mem0 to process
            contextual_message = f"User interaction with product: {product_info.get('name', 'Unknown')} (SKU: {product_info.get('sku', 'N/A')}). User said: {user_message}"
            
            # Store interaction in Mem0 - custom prompts will extract preferences
            await self.mem0_manager.add_conversation_memory(
                user_id=normalized_phone,
                user_message=contextual_message,
                bot_response=f"Product shown: {product_info.get('name')} - {interaction_type}",
                metadata={
                    "interaction_type": "product_interaction",
                    "product_info": product_info,
                    "response_type": interaction_type
                }
            )
            
        except Exception as e:
            logger.error(f"Error handling product interaction: {e}")
    
    async def get_product_recommendations(
        self,
        phone_number: str,
        current_product: Optional[Dict[str, Any]] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Get personalized product recommendations"""
        try:
            from src.services.message_service import MessageService
            normalized_phone = MessageService.normalize_phone_number(phone_number)
            
            # Get user context
            context = await self.get_personalized_context(normalized_phone)
            
            if not context["personalization_ready"]:
                return []
            
            recommendations = []
            
            # If current product provided, find similar based on user preferences
            if current_product:
                similar = await self.mem0_manager.search_similar_products(
                    user_id=normalized_phone,
                    product_description=f"{current_product.get('name')} {current_product.get('category')}",
                    limit=limit
                )
                recommendations.extend(similar)
            
            # Add recommendations based on preferences
            preferences = context.get("preferences", {})
            if "product_preferences" in preferences:
                prefs = preferences["product_preferences"]
                # This would integrate with your product search
                # For now, return preference data
                recommendations.append({
                    "type": "preference_based",
                    "criteria": prefs,
                    "relevance_score": 0.8
                })
            
            return recommendations[:limit]
            
        except Exception as e:
            logger.error(f"Error getting product recommendations: {e}")
            return []
    
    
    async def _update_behavioral_patterns(self, phone_number: str) -> None:
        """Update user behavioral patterns based on conversation history"""
        try:
            # Get recent conversation history
            session = await self.session_manager.get_session(phone_number)
            conversation_history = session.get("conversation_history", [])
            
            if len(conversation_history) < 5:
                return
            
            # Extract patterns from recent conversations
            recent_messages = [
                msg for msg in conversation_history[-20:]
                if msg.get("role") == "user"
            ]
            
            # Analyze response patterns
            response_times = []
            message_lengths = []
            
            for msg in recent_messages:
                content = msg.get("content", "")
                message_lengths.append(len(content))
            
            # Calculate behavioral metrics
            avg_message_length = sum(message_lengths) / len(message_lengths) if message_lengths else 0
            
            patterns = {
                "average_message_length": avg_message_length,
                "communication_style": "concise" if avg_message_length < 50 else "detailed",
                "interaction_count": len(recent_messages),
                "last_analysis": datetime.now(timezone.utc).isoformat()
            }
            
            # Update patterns in Mem0
            await self.mem0_manager.update_behavioral_pattern(
                user_id=phone_number,
                pattern_type="communication",
                pattern_data=patterns
            )
            
            # Update cache
            self._update_cache[normalized_phone] = datetime.now(timezone.utc)
            
        except Exception as e:
            logger.error(f"Error updating behavioral patterns: {e}")
    
    
    async def _generate_recommendations(
        self,
        phone_number: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate recommendations based on user context"""
        recommendations = {
            "products": [],
            "categories": [],
            "search_queries": []
        }
        
        preferences = context.get("preferences", {})
        
        # Generate category recommendations
        if "product_preferences" in preferences:
            prefs = preferences["product_preferences"]
            if "categories" in prefs:
                recommendations["categories"] = prefs["categories"][:5]
        
        # Generate search query recommendations
        if "behavioral_patterns" in context:
            patterns = context["behavioral_patterns"]
            if patterns.get("communication", {}).get("communication_style") == "concise":
                recommendations["search_queries"] = ["Show popular items", "Best sellers"]
            else:
                recommendations["search_queries"] = ["Show me detailed options", "Compare products"]
        
        return recommendations
    
    def _should_update_patterns(self, phone_number: str) -> bool:
        """Check if behavioral patterns should be updated"""
        last_update = self._update_cache.get(phone_number)
        if not last_update:
            return True
        
        return (datetime.now(timezone.utc) - last_update).seconds > self._cache_ttl
    
    def _empty_personalized_context(self, phone_number: str) -> Dict[str, Any]:
        """Return empty personalized context"""
        return {
            "user_id": phone_number,
            "preferences": {},
            "behavioral_patterns": {},
            "personalization_ready": False,
            "summary": {
                "user_id": phone_number,
                "total_memories": 0,
                "personalization_ready": False
            },
            "recommendations": {}
        }
    
    async def start_background_sync(self, interval_minutes: int = 30):
        """Start background batch sync task"""
        async def batch_sync_loop():
            while True:
                try:
                    logger.info("Starting background batch sync")
                    results = await self.sync_service.batch_sync_all_users(limit=50)
                    logger.info(f"Batch sync completed: {results}")
                except Exception as e:
                    logger.error(f"Error in background batch sync: {e}")
                
                # Wait for next interval
                await asyncio.sleep(interval_minutes * 60)
        
        # Start the background task
        if not self._sync_task or self._sync_task.done():
            self._sync_task = asyncio.create_task(batch_sync_loop())
            logger.info(f"Started background sync task with {interval_minutes} minute interval")
    
    async def get_customer_insights_from_db(self, phone_number: str) -> Optional[Dict[str, Any]]:
        """Get customer insights directly from MongoDB"""
        try:
            return await self.sync_service.get_customer_insights(phone_number)
        except Exception as e:
            logger.error(f"Error getting customer insights from DB: {e}")
            return None