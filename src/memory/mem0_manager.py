"""
Mem0 Memory Manager with robust error handling and MongoDB integration
"""

import asyncio
import logging
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone
import json

from src.core.mem0_config import create_async_memory, get_personalization_config

logger = logging.getLogger(__name__)


class Mem0Manager:
    """
    Singleton manager for Mem0 operations with MongoDB backend
    """
    
    _instance = None
    _lock = asyncio.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Mem0Manager, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance
    
    def __init__(self):
        if not self.initialized:
            self.async_memory: Optional[Any] = None
            self.mem0_enabled: bool = True
            self.initialization_lock = asyncio.Lock()
            self.personalization_config = get_personalization_config()
            # Simple embedding cache for common phrases
            self._embedding_cache = {}
            self._cache_max_size = 100
            self._cache_hits = 0
            self._cache_misses = 0
            self.initialized = True
    
    async def initialize(self) -> bool:
        """Initialize Mem0 connection"""
        if not self.mem0_enabled:
            logger.debug("Mem0 is disabled")
            return False
        
        if self.async_memory is not None:
            logger.debug("Mem0 already initialized")
            return True
        
        async with self.initialization_lock:
            # Double-check after acquiring lock
            if self.async_memory is not None:
                return True
            
            logger.info("Initializing Mem0 manager...")
            try:
                # Create async memory (now an async function)
                self.async_memory = await create_async_memory()
                if self.async_memory:
                    logger.info("Mem0 AsyncMemory initialized successfully")
                    logger.debug(f"AsyncMemory instance type: {type(self.async_memory)}")
                    logger.debug(f"AsyncMemory instance methods: {[m for m in dir(self.async_memory) if not m.startswith('_')]}")
                    return True
                else:
                    logger.error("Failed to create AsyncMemory instance")
                    self.mem0_enabled = False
                    return False
            except Exception as e:
                logger.error(f"Failed to initialize Mem0 manager: {e}")
                import traceback
                logger.error(traceback.format_exc())
                self.mem0_enabled = False
                return False
    
    async def add_conversation_memory(
        self, 
        user_id: str, 
        user_message: str,
        bot_response: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """Add a conversation exchange to memory"""
        import time
        method_start = time.time()
        
        init_start = time.time()
        if not await self.initialize():
            logger.debug("Mem0 not initialized, skipping conversation memory")
            return None
        init_time = time.time() - init_start
        if init_time > 0.1:  # Only log if initialization took time
            logger.debug(f"Mem0 initialization check took {init_time:.3f}s")
        
        try:
            # Format conversation for memory
            conversation = f"User: {user_message}\nAssistant: {bot_response}"
            
            # Enhance metadata
            enhanced_metadata = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "conversation_type": "whatsapp_chat",
                "message_pair": True,
                **(metadata or {})
            }
            
            logger.debug(f"Adding conversation memory for user {user_id}: {conversation[:100]}...")
            
            # Check embedding cache for common short messages
            cache_key = None
            if len(user_message) < 50:  # Only cache short messages
                cache_key = f"{user_message.lower().strip()}:{bot_response[:50].lower().strip()}"
                if cache_key in self._embedding_cache:
                    self._cache_hits += 1
                    logger.info(f"Embedding cache HIT! Cache stats: {self._cache_hits} hits, {self._cache_misses} misses")
                    # Still need to store in Mem0, but embeddings are cached
                else:
                    self._cache_misses += 1
            
            # Add to memory - this is where embedding happens
            add_start = time.time()
            logger.debug(f"Calling memory.add with conversation length: {len(conversation)}")
            
            # Use AsyncMemory
            result = await self.async_memory.add(
                messages=conversation,
                user_id=user_id,
                metadata=enhanced_metadata
            )
            
            add_time = time.time() - add_start
            logger.info(f"memory.add() took {add_time:.3f}s (this includes embedding generation)")
            
            # Cache the result for common phrases
            if cache_key and cache_key not in self._embedding_cache:
                # Simple LRU: remove oldest if cache is full
                if len(self._embedding_cache) >= self._cache_max_size:
                    # Remove first (oldest) item
                    oldest = next(iter(self._embedding_cache))
                    del self._embedding_cache[oldest]
                    logger.debug(f"Evicted oldest cache entry: {oldest[:30]}...")
                
                self._embedding_cache[cache_key] = result
                logger.debug(f"Cached embedding for: {cache_key[:50]}...")
            
            logger.info(f"Stored conversation memory for user {user_id}")
            logger.debug(f"Add result type: {type(result)}")
            logger.debug(f"Add result: {result}")
            
            if isinstance(result, dict):
                # Check if result has 'results' key (new format)
                if 'results' in result and isinstance(result['results'], list) and len(result['results']) > 0:
                    memory_id = result['results'][0].get('id')
                else:
                    # Otherwise try direct 'id' key (old format)
                    memory_id = result.get("id")
            elif isinstance(result, str):
                memory_id = result
            else:
                logger.warning(f"Unexpected result type from memory.add: {type(result)}")
                memory_id = None
            
            total_time = time.time() - method_start
            logger.info(f"add_conversation_memory total time: {total_time:.3f}s")
            
            return memory_id
            
        except Exception as e:
            logger.error(f"Failed to add conversation memory: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    async def add_user_preference(
        self,
        user_id: str,
        preference_type: str,
        preference_data: Dict[str, Any]
    ) -> Optional[str]:
        """Add or update user preference"""
        if not await self.initialize():
            return None
        
        try:
            # Create preference memory
            memory_content = f"User preference - {preference_type}: {json.dumps(preference_data)}"
            
            metadata = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "memory_type": "preference",
                "preference_type": preference_type,
                "preference_data": preference_data
            }
            
            result = await self.async_memory.add(
                messages=memory_content,
                user_id=user_id,
                metadata=metadata
            )
            
            logger.debug(f"Stored {preference_type} preference for user {user_id}")
            return result.get("id") if isinstance(result, dict) else None
            
        except Exception as e:
            logger.error(f"Failed to add user preference: {e}")
            return None
    
    async def get_user_context(
        self,
        user_id: str,
        query: Optional[str] = None,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Get relevant user context for personalization"""
        if not await self.initialize():
            return self._empty_context()
        
        try:
            context = {
                "memories": [],
                "preferences": {},
                "behavioral_patterns": {},
                "recent_interactions": [],
                "personalization_ready": False
            }
            
            # Get all memories for user
            if query:
                # Search for relevant memories
                logger.debug(f"Searching memories for user {user_id} with query: {query}")
                memories = await self.async_memory.search(
                    query=query,
                    user_id=user_id,
                    limit=limit
                )
                logger.debug(f"Search returned type: {type(memories)}")
            else:
                # Get recent memories
                logger.debug(f"Getting all memories for user {user_id}")
                memories = await self.async_memory.get_all(
                    user_id=user_id,
                    limit=limit
                )
                logger.debug(f"Get all returned type: {type(memories)}")
            
            # Log the raw memories response
            logger.debug(f"Raw memories response: {memories}")
            
            if not memories:
                logger.debug(f"No memories found for user {user_id}")
                return context
            
            # Check if memories is a dict with a specific structure
            if isinstance(memories, dict):
                logger.debug(f"Memories is a dict with keys: {list(memories.keys())}")
                # Check if it has a 'results' or 'memories' key
                if 'results' in memories:
                    memories = memories['results']
                    logger.debug(f"Extracted results from memories dict")
                elif 'memories' in memories:
                    memories = memories['memories']
                    logger.debug(f"Extracted memories from memories dict")
            
            logger.debug(f"Found {len(memories) if hasattr(memories, '__len__') else 'unknown'} memories for user {user_id}")
            
            # Ensure memories is iterable
            if not hasattr(memories, '__iter__'):
                logger.error(f"Memories is not iterable: {type(memories)}")
                return context
            
            # Process memories into context
            for memory in memories:
                # Handle different memory formats
                if isinstance(memory, str):
                    logger.warning(f"Memory is string format: {memory[:100]}...")
                    continue
                elif not isinstance(memory, dict):
                    logger.warning(f"Unexpected memory format: {type(memory)}")
                    continue
                    
                memory_data = memory.get("memory", "")
                metadata = memory.get("metadata", {})
                
                # Add to appropriate context section
                if metadata.get("memory_type") == "preference":
                    pref_type = metadata.get("preference_type", "general")
                    context["preferences"][pref_type] = metadata.get("preference_data", {})
                
                elif metadata.get("memory_type") == "behavioral_pattern":
                    pattern_type = metadata.get("pattern_type", "general")
                    context["behavioral_patterns"][pattern_type] = metadata.get("pattern_data", {})
                
                elif metadata.get("conversation_type") == "whatsapp_chat":
                    context["recent_interactions"].append({
                        "content": memory_data,
                        "timestamp": metadata.get("timestamp"),
                        "metadata": metadata
                    })
                
                # Add to general memories
                context["memories"].append({
                    "id": memory.get("id"),
                    "content": memory_data,
                    "metadata": metadata,
                    "created_at": memory.get("created_at")
                })
            
            # Check if we have enough data for personalization
            context["personalization_ready"] = (
                len(context["memories"]) >= self.personalization_config["min_interactions"]
            )
            
            return context
            
        except Exception as e:
            logger.error(f"Failed to get user context: {e}")
            return self._empty_context()
    
    async def search_similar_products(
        self,
        user_id: str,
        product_description: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for products similar to what user has liked before"""
        if not await self.initialize():
            return []
        
        try:
            # Search memories for similar products
            results = await self.async_memory.search(
                query=f"product preference liked {product_description}",
                user_id=user_id,
                limit=limit
            )
            
            similar_products = []
            for result in results:
                metadata = result.get("metadata", {})
                if metadata.get("memory_type") == "product_interaction":
                    similar_products.append({
                        "product": metadata.get("product_data", {}),
                        "interaction": metadata.get("interaction_type"),
                        "timestamp": metadata.get("timestamp"),
                        "relevance_score": result.get("score", 0)
                    })
            
            return similar_products
            
        except Exception as e:
            logger.error(f"Failed to search similar products: {e}")
            return []
    
    async def update_behavioral_pattern(
        self,
        user_id: str,
        pattern_type: str,
        pattern_data: Dict[str, Any]
    ) -> bool:
        """Update user behavioral pattern"""
        if not await self.initialize():
            return False
        
        try:
            # Create behavioral pattern memory
            memory_content = f"User behavioral pattern - {pattern_type}: {json.dumps(pattern_data)}"
            
            metadata = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "memory_type": "behavioral_pattern",
                "pattern_type": pattern_type,
                "pattern_data": pattern_data
            }
            
            await self.async_memory.add(
                messages=memory_content,
                user_id=user_id,
                metadata=metadata
            )
            
            logger.debug(f"Updated {pattern_type} pattern for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update behavioral pattern: {e}")
            return False
    
    async def get_personalization_summary(self, user_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Get a summary of user's personalization data"""
        # Use provided context or fetch new one
        if context is None:
            context = await self.get_user_context(user_id, limit=50)
        
        summary = {
            "user_id": user_id,
            "total_memories": len(context["memories"]),
            "preferences": context["preferences"],
            "behavioral_patterns": context["behavioral_patterns"],
            "personalization_ready": context["personalization_ready"],
            "last_interaction": None,
            "interaction_frequency": "unknown",
            "preferred_categories": [],
            "price_sensitivity": "unknown",
            "decision_speed": "unknown"
        }
        
        # Extract insights from memories
        if context["recent_interactions"]:
            # Get last interaction time
            last_interaction = max(
                context["recent_interactions"],
                key=lambda x: x.get("timestamp", "")
            )
            summary["last_interaction"] = last_interaction.get("timestamp")
            
            # Analyze interaction patterns
            # This would be enhanced with actual analysis logic
            summary["interaction_frequency"] = self._analyze_interaction_frequency(
                context["recent_interactions"]
            )
        
        return summary
    
    def _empty_context(self) -> Dict[str, Any]:
        """Return empty context structure"""
        return {
            "memories": [],
            "preferences": {},
            "behavioral_patterns": {},
            "recent_interactions": [],
            "personalization_ready": False
        }
    
    def _analyze_interaction_frequency(self, interactions: List[Dict]) -> str:
        """Analyze user interaction frequency"""
        if len(interactions) < 2:
            return "new_user"
        
        # Simple frequency analysis (can be enhanced)
        timestamps = []
        for interaction in interactions:
            ts = interaction.get("timestamp")
            if ts:
                try:
                    timestamps.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
                except:
                    pass
        
        if len(timestamps) < 2:
            return "unknown"
        
        # Calculate average time between interactions
        timestamps.sort()
        total_diff = (timestamps[-1] - timestamps[0]).total_seconds()
        avg_hours = total_diff / (len(timestamps) - 1) / 3600
        
        if avg_hours < 24:
            return "very_frequent"
        elif avg_hours < 72:
            return "frequent"
        elif avg_hours < 168:  # 1 week
            return "moderate"
        else:
            return "infrequent"
    
    def cleanup(self):
        """Cleanup resources"""
        try:
            logger.info("Mem0 manager cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


# Global instance
mem0_manager = Mem0Manager()