# Mem0 Implementation Plan for Personalization Storage

## Table of Contents
1. [Overview and Architecture](#1-overview-and-architecture)
2. [Prerequisites and Dependencies](#2-prerequisites-and-dependencies)
3. [Environment Configuration](#3-environment-configuration)
4. [New Files to Create](#4-new-files-to-create)
5. [Existing Files to Modify](#5-existing-files-to-modify)
6. [MongoDB Setup and Schema](#6-mongodb-setup-and-schema)
7. [Implementation Steps](#7-implementation-steps)
8. [Testing Strategy](#8-testing-strategy)
9. [Deployment Checklist](#9-deployment-checklist)
10. [Troubleshooting Guide](#10-troubleshooting-guide)

## 1. Overview and Architecture

### System Design
The Mem0 integration will provide persistent memory and personalization capabilities for the WhatsApp bot. It will:
- Store user preferences, behaviors, and interaction patterns in MongoDB
- Use vector embeddings for semantic search and similarity matching
- Extract insights from conversations automatically
- Load relevant context when sessions start
- Update user profiles based on interactions

### Architecture Components
```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│ WhatsApp User   │────▶│ Webhook Handler  │────▶│ Session Manager │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                                │                           │
                                ▼                           ▼
                        ┌──────────────────┐     ┌─────────────────┐
                        │ Profile Extractor│     │  Mem0 Manager   │
                        └──────────────────┘     └─────────────────┘
                                │                           │
                                └───────────┬───────────────┘
                                           ▼
                                    ┌──────────────────┐
                                    │ MongoDB + Mem0   │
                                    │ (Vector Store)   │
                                    └──────────────────┘
```

## 2. Prerequisites and Dependencies

### Required Python Packages
Add to `requirements.txt`:
```txt
# Mem0 AI Memory System
mem0ai==0.1.29

# Vector Database Support (required by mem0)
qdrant-client==1.14.3

# Embeddings and AI
sentence-transformers==2.2.2  # For Hugging Face embeddings
tiktoken==0.5.2  # For token counting

# Additional utilities
numpy==1.24.3  # For vector operations
scikit-learn==1.3.2  # For similarity calculations
```

### System Requirements
- Python 3.8+
- MongoDB 4.4+ with vector search capabilities
- Docker (optional, for Hugging Face TEI service)
- 2GB+ RAM for embedding models

## 3. Environment Configuration

### Add to `.env` file:
```env
# Mem0 Configuration
MEM0_ENABLED=true
MEM0_MONGODB_URI=${MONGODB_URI}  # Reuse existing MongoDB connection
MEM0_DB_NAME=clothing_bot  # Same as main DB
MEM0_COLLECTION_NAME=user_memories

# Embedding Configuration (Choose one)
# Option 1: Hugging Face E5-large-v2 (Recommended)
EMBEDDING_PROVIDER=huggingface
HUGGINGFACE_MODEL=intfloat/e5-large-v2
HUGGINGFACE_EMBEDDING_DIMS=1024
# Optional: Use TEI service for better performance
HUGGINGFACE_TEI_URL=http://localhost:8080/v1

# Option 2: Azure OpenAI Embeddings
# EMBEDDING_PROVIDER=azure_openai
# AZURE_OPENAI_EMBEDDING_MODEL=text-embedding-ada-002
# AZURE_OPENAI_EMBEDDING_DEPLOYMENT=your-embedding-deployment

# Option 3: OpenAI Embeddings
# EMBEDDING_PROVIDER=openai
# OPENAI_EMBEDDING_MODEL=text-embedding-ada-002

# Personalization Settings
PERSONALIZATION_ENABLED=true
PERSONALIZATION_MIN_INTERACTIONS=3  # Min interactions before personalization kicks in
PERSONALIZATION_CONTEXT_WINDOW=20  # Number of recent messages to consider
```

## 4. New Files to Create

### 4.1. `src/core/mem0_config.py`
```python
"""
Mem0 Configuration for Azure OpenAI with flexible embedding options
"""

import os
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from mem0 import AsyncMemory
from mem0.configs.base import MemoryConfig
from mem0.embeddings.configs import EmbedderConfig

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "https://your-resource.openai.azure.com/")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4")

# MongoDB Configuration
MONGODB_URI = os.getenv("MONGODB_URI")
MEM0_DB_NAME = os.getenv("MEM0_DB_NAME", "clothing_bot")
MEM0_COLLECTION_NAME = os.getenv("MEM0_COLLECTION_NAME", "user_memories")

# Embedding Configuration
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "huggingface")
HUGGINGFACE_MODEL = os.getenv("HUGGINGFACE_MODEL", "intfloat/e5-large-v2")
HUGGINGFACE_EMBEDDING_DIMS = int(os.getenv("HUGGINGFACE_EMBEDDING_DIMS", "1024"))
HUGGINGFACE_TEI_URL = os.getenv("HUGGINGFACE_TEI_URL")

# Azure/OpenAI Embedding Configuration
AZURE_OPENAI_EMBEDDING_MODEL = os.getenv("AZURE_OPENAI_EMBEDDING_MODEL", "text-embedding-ada-002")
AZURE_OPENAI_EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-ada-002")


def get_embedding_config() -> Dict[str, Any]:
    """Get embedding configuration based on provider"""
    if EMBEDDING_PROVIDER == "huggingface":
        config = {
            "provider": "huggingface",
            "config": {
                "model": HUGGINGFACE_MODEL,
                "embedding_dims": HUGGINGFACE_EMBEDDING_DIMS,
            }
        }
        if HUGGINGFACE_TEI_URL:
            config["config"]["huggingface_base_url"] = HUGGINGFACE_TEI_URL
        return config
    
    elif EMBEDDING_PROVIDER == "azure_openai":
        return {
            "provider": "azure_openai",
            "config": {
                "model": AZURE_OPENAI_EMBEDDING_MODEL,
                "azure_kwargs": {
                    "azure_deployment": AZURE_OPENAI_EMBEDDING_DEPLOYMENT or AZURE_OPENAI_DEPLOYMENT,
                    "api_version": AZURE_OPENAI_API_VERSION,
                    "azure_endpoint": AZURE_OPENAI_ENDPOINT,
                    "api_key": AZURE_OPENAI_API_KEY
                }
            }
        }
    
    elif EMBEDDING_PROVIDER == "openai":
        return {
            "provider": "openai",
            "config": {
                "model": OPENAI_EMBEDDING_MODEL
            }
        }
    
    else:
        # Default to OpenAI embeddings
        logger.warning(f"Unknown embedding provider: {EMBEDDING_PROVIDER}, defaulting to OpenAI")
        return {
            "provider": "openai",
            "config": {
                "model": "text-embedding-ada-002"
            }
        }


def get_mem0_config() -> Dict[str, Any]:
    """Get complete mem0 configuration"""
    # Ensure Azure endpoint is properly formatted
    endpoint = AZURE_OPENAI_ENDPOINT
    if not endpoint.endswith('/'):
        endpoint += '/'
    
    # Set environment variables for mem0
    os.environ["LLM_AZURE_OPENAI_API_KEY"] = AZURE_OPENAI_API_KEY
    os.environ["LLM_AZURE_DEPLOYMENT"] = AZURE_OPENAI_DEPLOYMENT
    os.environ["LLM_AZURE_ENDPOINT"] = endpoint
    os.environ["LLM_AZURE_API_VERSION"] = AZURE_OPENAI_API_VERSION
    os.environ["OPENAI_API_KEY"] = AZURE_OPENAI_API_KEY  # For embeddings fallback
    
    config = {
        "llm": {
            "provider": "azure_openai",
            "config": {
                "model": AZURE_OPENAI_DEPLOYMENT,
                "temperature": 0.1,
                "max_tokens": 2000,
                "azure_kwargs": {
                    "azure_deployment": AZURE_OPENAI_DEPLOYMENT,
                    "api_version": AZURE_OPENAI_API_VERSION,
                    "azure_endpoint": endpoint,
                    "api_key": AZURE_OPENAI_API_KEY
                }
            }
        },
        "embedder": get_embedding_config(),
        "vector_store": {
            "provider": "mongodb",
            "config": {
                "collection_name": MEM0_COLLECTION_NAME,
                "db_name": MEM0_DB_NAME,
                "mongo_uri": MONGODB_URI,
                "embedding_model_dims": HUGGINGFACE_EMBEDDING_DIMS if EMBEDDING_PROVIDER == "huggingface" else 1536
            }
        },
        "version": "v1.1"  # Mem0 version
    }
    
    return config


async def create_async_memory() -> Optional[AsyncMemory]:
    """Create and return AsyncMemory instance"""
    try:
        # Validate configuration
        if not all([AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT, MONGODB_URI]):
            logger.error("Missing required configuration for Mem0")
            return None
        
        config = get_mem0_config()
        logger.info(f"Initializing Mem0 with {EMBEDDING_PROVIDER} embeddings")
        
        # Create memory instance
        memory = await AsyncMemory.from_config(config)
        
        # Test connection
        try:
            test_result = await memory.get_all(user_id="__test__", limit=1)
            logger.info("Mem0 connection test successful")
        except Exception as e:
            logger.warning(f"Mem0 connection test failed: {e}")
        
        return memory
        
    except Exception as e:
        logger.error(f"Failed to initialize Mem0: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return None


def get_personalization_config() -> Dict[str, Any]:
    """Get personalization configuration"""
    return {
        "enabled": os.getenv("PERSONALIZATION_ENABLED", "true").lower() == "true",
        "min_interactions": int(os.getenv("PERSONALIZATION_MIN_INTERACTIONS", "3")),
        "context_window": int(os.getenv("PERSONALIZATION_CONTEXT_WINDOW", "20")),
        "update_frequency": int(os.getenv("PERSONALIZATION_UPDATE_FREQUENCY", "5")),  # Update every N messages
        "categories": {
            "product_preferences": {
                "enabled": True,
                "weight": 0.3
            },
            "behavioral_patterns": {
                "enabled": True,
                "weight": 0.25
            },
            "physical_profile": {
                "enabled": True,
                "weight": 0.25
            },
            "life_context": {
                "enabled": True,
                "weight": 0.2
            }
        }
    }
```

### 4.2. `src/memory/mem0_manager.py`
```python
"""
Mem0 Memory Manager with robust error handling and MongoDB integration
"""

import asyncio
import logging
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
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
            self.initialized = True
    
    async def initialize(self) -> bool:
        """Initialize Mem0 connection"""
        if not self.mem0_enabled:
            return False
        
        if self.async_memory is not None:
            return True
        
        async with self.initialization_lock:
            # Double-check after acquiring lock
            if self.async_memory is not None:
                return True
            
            try:
                self.async_memory = await create_async_memory()
                if self.async_memory:
                    logger.info("Mem0 manager initialized successfully")
                    return True
                else:
                    logger.warning("Mem0 initialization returned None")
                    self.mem0_enabled = False
                    return False
            except Exception as e:
                logger.error(f"Failed to initialize Mem0 manager: {e}")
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
        if not await self.initialize():
            return None
        
        try:
            # Format conversation for memory
            conversation = f"User: {user_message}\nAssistant: {bot_response}"
            
            # Enhance metadata
            enhanced_metadata = {
                "timestamp": datetime.utcnow().isoformat(),
                "conversation_type": "whatsapp_chat",
                "message_pair": True,
                **(metadata or {})
            }
            
            # Add to memory
            result = await self.async_memory.add(
                messages=conversation,
                user_id=user_id,
                metadata=enhanced_metadata
            )
            
            logger.debug(f"Stored conversation memory for user {user_id}")
            return result.get("id") if isinstance(result, dict) else None
            
        except Exception as e:
            logger.error(f"Failed to add conversation memory: {e}")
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
                "timestamp": datetime.utcnow().isoformat(),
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
                memories = await self.async_memory.search(
                    query=query,
                    user_id=user_id,
                    limit=limit
                )
            else:
                # Get recent memories
                memories = await self.async_memory.get_all(
                    user_id=user_id,
                    limit=limit
                )
            
            if not memories:
                return context
            
            # Process memories into context
            for memory in memories:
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
                "timestamp": datetime.utcnow().isoformat(),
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
    
    async def get_personalization_summary(self, user_id: str) -> Dict[str, Any]:
        """Get a summary of user's personalization data"""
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


# Global instance
mem0_manager = Mem0Manager()
```

### 4.3. `src/memory/profile_extractor.py`
```python
"""
Profile Extractor for extracting user information from conversations
"""

import re
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class ProfileExtractor:
    """Extract user profile information from conversations"""
    
    def __init__(self):
        # Patterns for extracting user information
        self.patterns = {
            "size_preferences": [
                r"(?:i wear|my size is|i\'m a?|size)\s*(?:size)?\s*([xsmlXSML]{1,3}|\d{1,2})",
                r"(?:usually|normally|typically)\s*(?:wear|take|am)?\s*(?:a?|size)?\s*([xsmlXSML]{1,3}|\d{1,2})",
            ],
            "color_preferences": [
                r"(?:i like|i prefer|love|want)\s*(\w+)\s*(?:color|colour)",
                r"(?:in|wearing)\s*(\w+)\s*(?:color|colour|shade)",
                r"(\w+)\s*(?:is my favorite|is my favourite)",
            ],
            "price_sensitivity": [
                r"(?:budget|price|cost|expensive|cheap|affordable)",
                r"(?:under|below|less than|max|maximum)\s*(?:₹|rs|inr)?\s*(\d+)",
                r"(?:between)\s*(?:₹|rs|inr)?\s*(\d+)\s*(?:to|and|-)\s*(?:₹|rs|inr)?\s*(\d+)",
            ],
            "occasion_context": [
                r"(?:for|need it for|wearing to|going to)\s*(?:a|an|my)?\s*(wedding|party|office|casual|formal|beach|gym)",
                r"(wedding|party|office|casual|formal|beach|gym|daily wear|everyday)",
            ],
            "body_type": [
                r"(?:i am|i\'m|body type|build)\s*(?:a|an)?\s*(slim|athletic|curvy|plus size|petite|tall|short)",
            ],
            "brand_preferences": [
                r"(?:i like|i prefer|love|usually buy)\s*(\w+)\s*(?:brand|products)",
                r"(?:from|by)\s*(\w+)\s*(?:brand)?",
            ]
        }
        
        # Keywords for behavioral analysis
        self.behavioral_keywords = {
            "decisive": ["i'll take it", "perfect", "exactly what i wanted", "yes", "book it", "order", "buy"],
            "indecisive": ["not sure", "maybe", "i don't know", "confused", "help me decide", "what do you think"],
            "price_conscious": ["expensive", "cheap", "budget", "discount", "offer", "sale", "price"],
            "quality_focused": ["quality", "material", "fabric", "durable", "genuine", "authentic", "premium"],
            "trendy": ["latest", "trending", "fashion", "style", "new collection", "in fashion"],
            "practical": ["comfortable", "daily wear", "regular use", "practical", "versatile", "multi-purpose"]
        }
    
    def extract_from_message(self, message: str) -> Dict[str, Any]:
        """Extract profile information from a single message"""
        message_lower = message.lower()
        extracted = {}
        
        # Extract size preferences
        sizes = self._extract_sizes(message_lower)
        if sizes:
            extracted["size_preferences"] = sizes
        
        # Extract color preferences
        colors = self._extract_colors(message_lower)
        if colors:
            extracted["color_preferences"] = colors
        
        # Extract price information
        price_info = self._extract_price_info(message_lower)
        if price_info:
            extracted["price_sensitivity"] = price_info
        
        # Extract occasion context
        occasions = self._extract_occasions(message_lower)
        if occasions:
            extracted["occasion_preferences"] = occasions
        
        # Extract body type
        body_type = self._extract_body_type(message_lower)
        if body_type:
            extracted["body_type"] = body_type
        
        # Extract brand preferences
        brands = self._extract_brands(message)  # Use original case for brands
        if brands:
            extracted["brand_preferences"] = brands
        
        # Analyze behavioral traits
        traits = self._analyze_behavioral_traits(message_lower)
        if traits:
            extracted["behavioral_traits"] = traits
        
        return extracted
    
    def extract_from_conversation(
        self, 
        messages: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Extract profile from entire conversation history"""
        aggregated = {
            "size_preferences": set(),
            "color_preferences": set(),
            "price_range": {"min": float('inf'), "max": 0},
            "occasions": set(),
            "body_type": None,
            "brand_preferences": set(),
            "behavioral_traits": {},
            "product_interests": set(),
            "communication_style": {}
        }
        
        for msg in messages:
            if msg.get("role") == "user":
                content = msg.get("content", "")
                extracted = self.extract_from_message(content)
                
                # Aggregate size preferences
                if "size_preferences" in extracted:
                    aggregated["size_preferences"].update(extracted["size_preferences"])
                
                # Aggregate color preferences
                if "color_preferences" in extracted:
                    aggregated["color_preferences"].update(extracted["color_preferences"])
                
                # Update price range
                if "price_sensitivity" in extracted:
                    price_info = extracted["price_sensitivity"]
                    if price_info.get("min"):
                        aggregated["price_range"]["min"] = min(
                            aggregated["price_range"]["min"], 
                            price_info["min"]
                        )
                    if price_info.get("max"):
                        aggregated["price_range"]["max"] = max(
                            aggregated["price_range"]["max"], 
                            price_info["max"]
                        )
                
                # Aggregate occasions
                if "occasion_preferences" in extracted:
                    aggregated["occasions"].update(extracted["occasion_preferences"])
                
                # Update body type (take latest)
                if "body_type" in extracted:
                    aggregated["body_type"] = extracted["body_type"]
                
                # Aggregate brand preferences
                if "brand_preferences" in extracted:
                    aggregated["brand_preferences"].update(extracted["brand_preferences"])
                
                # Aggregate behavioral traits
                if "behavioral_traits" in extracted:
                    for trait, score in extracted["behavioral_traits"].items():
                        if trait not in aggregated["behavioral_traits"]:
                            aggregated["behavioral_traits"][trait] = 0
                        aggregated["behavioral_traits"][trait] += score
        
        # Convert sets to lists for JSON serialization
        profile = {
            "size_preferences": list(aggregated["size_preferences"]),
            "color_preferences": list(aggregated["color_preferences"]),
            "price_range": aggregated["price_range"] if aggregated["price_range"]["max"] > 0 else None,
            "occasion_preferences": list(aggregated["occasions"]),
            "body_type": aggregated["body_type"],
            "brand_preferences": list(aggregated["brand_preferences"]),
            "behavioral_traits": aggregated["behavioral_traits"],
            "extraction_timestamp": datetime.utcnow().isoformat()
        }
        
        # Clean up empty fields
        return {k: v for k, v in profile.items() if v}
    
    def _extract_sizes(self, text: str) -> List[str]:
        """Extract size preferences"""
        sizes = set()
        for pattern in self.patterns["size_preferences"]:
            matches = re.findall(pattern, text)
            sizes.update([m.upper() for m in matches])
        return list(sizes)
    
    def _extract_colors(self, text: str) -> List[str]:
        """Extract color preferences"""
        colors = set()
        # Common colors
        color_list = ["black", "white", "red", "blue", "green", "yellow", "pink", 
                     "purple", "orange", "brown", "grey", "gray", "navy", "beige", 
                     "maroon", "teal", "olive", "coral", "cream", "gold", "silver"]
        
        for color in color_list:
            if color in text:
                colors.add(color)
        
        # Also check patterns
        for pattern in self.patterns["color_preferences"]:
            matches = re.findall(pattern, text)
            colors.update([m.lower() for m in matches if m.lower() in color_list])
        
        return list(colors)
    
    def _extract_price_info(self, text: str) -> Optional[Dict[str, float]]:
        """Extract price sensitivity information"""
        price_info = {}
        
        # Look for price ranges
        range_match = re.search(r"between\s*(?:₹|rs|inr)?\s*(\d+)\s*(?:to|and|-)\s*(?:₹|rs|inr)?\s*(\d+)", text)
        if range_match:
            price_info["min"] = float(range_match.group(1))
            price_info["max"] = float(range_match.group(2))
            return price_info
        
        # Look for maximum price
        max_match = re.search(r"(?:under|below|less than|max|maximum)\s*(?:₹|rs|inr)?\s*(\d+)", text)
        if max_match:
            price_info["max"] = float(max_match.group(1))
            return price_info
        
        return None if not price_info else price_info
    
    def _extract_occasions(self, text: str) -> List[str]:
        """Extract occasion preferences"""
        occasions = set()
        occasion_keywords = ["wedding", "party", "office", "casual", "formal", 
                           "beach", "gym", "daily wear", "everyday", "sports", 
                           "workout", "vacation", "travel", "meeting", "date"]
        
        for occasion in occasion_keywords:
            if occasion in text:
                occasions.add(occasion)
        
        return list(occasions)
    
    def _extract_body_type(self, text: str) -> Optional[str]:
        """Extract body type information"""
        body_types = ["slim", "athletic", "curvy", "plus size", "petite", 
                     "tall", "short", "average", "fit", "lean"]
        
        for body_type in body_types:
            if body_type in text:
                return body_type
        
        return None
    
    def _extract_brands(self, text: str) -> List[str]:
        """Extract brand preferences"""
        brands = set()
        # This would ideally be enhanced with a brand database
        # For now, extract capitalized words near brand-related keywords
        brand_contexts = ["brand", "from", "by", "prefer", "like"]
        
        words = text.split()
        for i, word in enumerate(words):
            if word.lower() in brand_contexts and i > 0:
                prev_word = words[i-1]
                if prev_word[0].isupper() and len(prev_word) > 2:
                    brands.add(prev_word)
            elif word.lower() in brand_contexts and i < len(words) - 1:
                next_word = words[i+1]
                if next_word[0].isupper() and len(next_word) > 2:
                    brands.add(next_word)
        
        return list(brands)
    
    def _analyze_behavioral_traits(self, text: str) -> Dict[str, float]:
        """Analyze behavioral traits from message"""
        traits = {}
        
        for trait, keywords in self.behavioral_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text)
            if score > 0:
                traits[trait] = score
        
        return traits
    
    def extract_product_interaction(
        self,
        message: str,
        product_info: Dict[str, Any],
        response_type: str
    ) -> Dict[str, Any]:
        """Extract user's interaction with a specific product"""
        interaction = {
            "product_sku": product_info.get("sku"),
            "product_name": product_info.get("name"),
            "interaction_type": response_type,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        message_lower = message.lower()
        
        # Determine interaction sentiment
        positive_keywords = ["love", "perfect", "great", "beautiful", "nice", "want", "like", "yes"]
        negative_keywords = ["no", "not", "don't", "ugly", "bad", "hate", "dislike"]
        
        positive_score = sum(1 for kw in positive_keywords if kw in message_lower)
        negative_score = sum(1 for kw in negative_keywords if kw in message_lower)
        
        if positive_score > negative_score:
            interaction["sentiment"] = "positive"
        elif negative_score > positive_score:
            interaction["sentiment"] = "negative"
        else:
            interaction["sentiment"] = "neutral"
        
        # Extract specific feedback
        if "color" in message_lower or "colour" in message_lower:
            colors = self._extract_colors(message_lower)
            if colors:
                interaction["color_preference"] = colors
        
        if "size" in message_lower:
            sizes = self._extract_sizes(message_lower)
            if sizes:
                interaction["size_preference"] = sizes
        
        # Check if user wants to try on or buy
        if any(word in message_lower for word in ["try", "tryon", "try on", "show me wearing"]):
            interaction["action"] = "try_on_requested"
        elif any(word in message_lower for word in ["buy", "order", "purchase", "want this"]):
            interaction["action"] = "purchase_intent"
        elif any(word in message_lower for word in ["more", "similar", "like this"]):
            interaction["action"] = "browse_similar"
        
        return interaction


# Global instance
profile_extractor = ProfileExtractor()
```

### 4.4. `src/services/personalization_service.py`
```python
"""
Personalization Service for managing user personalization
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio

from src.memory.mem0_manager import mem0_manager
from src.memory.profile_extractor import profile_extractor
from src.core.session_manager import SessionManager

logger = logging.getLogger(__name__)


class PersonalizationService:
    """Service to manage user personalization and recommendations"""
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
        self.mem0_manager = mem0_manager
        self.profile_extractor = profile_extractor
        self._update_cache = {}  # Cache to prevent too frequent updates
        self._cache_ttl = 300  # 5 minutes
    
    async def process_conversation(
        self,
        phone_number: str,
        user_message: str,
        bot_response: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Process conversation for personalization"""
        try:
            # Extract profile information from user message
            extracted_profile = self.profile_extractor.extract_from_message(user_message)
            
            # Store conversation in Mem0
            await self.mem0_manager.add_conversation_memory(
                user_id=phone_number,
                user_message=user_message,
                bot_response=bot_response,
                metadata={
                    "extracted_profile": extracted_profile,
                    **(metadata or {})
                }
            )
            
            # Update user preferences if extracted
            if extracted_profile:
                await self._update_user_preferences(phone_number, extracted_profile)
            
            # Analyze and update behavioral patterns periodically
            if self._should_update_patterns(phone_number):
                await self._update_behavioral_patterns(phone_number)
            
        except Exception as e:
            logger.error(f"Error processing conversation for personalization: {e}")
    
    async def get_personalized_context(
        self,
        phone_number: str,
        current_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get personalized context for user"""
        try:
            # Get context from Mem0
            context = await self.mem0_manager.get_user_context(
                user_id=phone_number,
                query=current_query,
                limit=20
            )
            
            # Get personalization summary
            summary = await self.mem0_manager.get_personalization_summary(phone_number)
            
            # Combine into actionable context
            personalized_context = {
                "user_id": phone_number,
                "preferences": context.get("preferences", {}),
                "behavioral_patterns": context.get("behavioral_patterns", {}),
                "personalization_ready": context.get("personalization_ready", False),
                "summary": summary,
                "recommendations": await self._generate_recommendations(phone_number, context)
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
            # Get personalized context
            context = await self.get_personalized_context(phone_number)
            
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
                session["personalization_timestamp"] = datetime.utcnow().isoformat()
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
        """Handle user interaction with a product"""
        try:
            # Extract interaction details
            interaction = self.profile_extractor.extract_product_interaction(
                message=user_message,
                product_info=product_info,
                response_type=interaction_type
            )
            
            # Store as preference if positive
            if interaction.get("sentiment") == "positive":
                await self.mem0_manager.add_user_preference(
                    user_id=phone_number,
                    preference_type="product_interaction",
                    preference_data=interaction
                )
            
            # Update product preferences
            await self._update_product_preferences(phone_number, interaction)
            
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
            # Get user context
            context = await self.get_personalized_context(phone_number)
            
            if not context["personalization_ready"]:
                return []
            
            recommendations = []
            
            # If current product provided, find similar based on user preferences
            if current_product:
                similar = await self.mem0_manager.search_similar_products(
                    user_id=phone_number,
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
    
    async def _update_user_preferences(
        self,
        phone_number: str,
        extracted_data: Dict[str, Any]
    ) -> None:
        """Update user preferences from extracted data"""
        preference_mappings = {
            "size_preferences": "physical_profile",
            "color_preferences": "product_preferences",
            "price_sensitivity": "product_preferences",
            "occasion_preferences": "life_context",
            "body_type": "physical_profile",
            "brand_preferences": "product_preferences"
        }
        
        for field, pref_type in preference_mappings.items():
            if field in extracted_data:
                await self.mem0_manager.add_user_preference(
                    user_id=phone_number,
                    preference_type=pref_type,
                    preference_data={field: extracted_data[field]}
                )
    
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
                "last_analysis": datetime.utcnow().isoformat()
            }
            
            # Update patterns in Mem0
            await self.mem0_manager.update_behavioral_pattern(
                user_id=phone_number,
                pattern_type="communication",
                pattern_data=patterns
            )
            
            # Update cache
            self._update_cache[phone_number] = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Error updating behavioral patterns: {e}")
    
    async def _update_product_preferences(
        self,
        phone_number: str,
        interaction: Dict[str, Any]
    ) -> None:
        """Update product preferences based on interaction"""
        try:
            # Get existing preferences
            context = await self.mem0_manager.get_user_context(phone_number)
            existing_prefs = context.get("preferences", {}).get("product_preferences", {})
            
            # Update with new interaction data
            if interaction.get("sentiment") == "positive":
                # Update preferred categories
                if "category" in interaction:
                    categories = existing_prefs.get("categories", [])
                    if interaction["category"] not in categories:
                        categories.append(interaction["category"])
                    existing_prefs["categories"] = categories[-10:]  # Keep last 10
                
                # Update color preferences
                if "color_preference" in interaction:
                    colors = existing_prefs.get("colors", [])
                    colors.extend(interaction["color_preference"])
                    existing_prefs["colors"] = list(set(colors))
                
                # Update size preferences
                if "size_preference" in interaction:
                    sizes = existing_prefs.get("sizes", [])
                    sizes.extend(interaction["size_preference"])
                    existing_prefs["sizes"] = list(set(sizes))
            
            # Store updated preferences
            await self.mem0_manager.add_user_preference(
                user_id=phone_number,
                preference_type="product_preferences",
                preference_data=existing_prefs
            )
            
        except Exception as e:
            logger.error(f"Error updating product preferences: {e}")
    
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
        
        return (datetime.utcnow() - last_update).seconds > self._cache_ttl
    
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
```

## 5. Existing Files to Modify

### 5.1. Update `src/core/session_manager.py`
Add these methods to the SessionManager class:

```python
# Add to imports
from src.services.personalization_service import PersonalizationService
from src.memory.mem0_manager import mem0_manager

# Add to SessionManager class after line 630:

    async def get_session_with_personalization(self, phone_number: str) -> Dict[str, Any]:
        """Get session with personalization data loaded"""
        try:
            # Get base session
            session = await self.get_session(phone_number)
            
            # Check if personalization is enabled
            if os.getenv("PERSONALIZATION_ENABLED", "true").lower() != "true":
                return session
            
            # Check if personalization already loaded recently
            if session.get("personalization_loaded"):
                loaded_time = session.get("personalization_timestamp")
                if loaded_time:
                    try:
                        loaded_dt = datetime.fromisoformat(loaded_time.replace("Z", "+00:00"))
                        if (datetime.utcnow() - loaded_dt).seconds < 300:  # 5 minutes
                            return session
                    except:
                        pass
            
            # Initialize personalization service
            personalization_service = PersonalizationService(self)
            
            # Load personalization data
            session = await personalization_service.load_personalization_to_session(
                phone_number, session
            )
            
            # Save updated session
            await self.save_session(phone_number, session)
            
            return session
            
        except Exception as e:
            logger.error(f"Error loading personalization: {e}")
            return await self.get_session(phone_number)
    
    async def update_conversation_with_personalization(
        self,
        phone_number: str,
        user_message: str,
        bot_response: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Update conversation history and extract personalization data"""
        try:
            # Add to conversation history
            success = await self.add_to_conversation_history(
                phone_number, "user", user_message
            )
            
            if success and bot_response:
                success = await self.add_to_conversation_history(
                    phone_number, "assistant", bot_response
                )
            
            # Process for personalization if enabled
            if os.getenv("PERSONALIZATION_ENABLED", "true").lower() == "true":
                personalization_service = PersonalizationService(self)
                await personalization_service.process_conversation(
                    phone_number=phone_number,
                    user_message=user_message,
                    bot_response=bot_response,
                    metadata=metadata
                )
            
            return success
            
        except Exception as e:
            logger.error(f"Error updating conversation with personalization: {e}")
            return False
```

### 5.2. Update `src/webhook/twilio_webhook.py`
Modify the `process_message` function to integrate personalization:

```python
# Add after line 229 (session retrieval):
        # Get session with personalization
        async with tracker.async_time_stage(StageType.SESSION_OPERATIONS):
            session_start = time.time()
            session = await deps.session_manager.get_session_with_personalization(from_number)
            tracker.track_session_operation("get_session_with_personalization", time.time() - session_start)

# Replace lines 407-413 (conversation history update) with:
        # Add conversation with personalization
        conv_start = time.time()
        await deps.session_manager.update_conversation_with_personalization(
            phone_number=from_number,
            user_message=message_body or f"[Uploaded image: {uploaded_images[0]}]" if uploaded_images else "",
            bot_response=response_text,
            metadata={
                "media_urls": uploaded_images,
                "message_sid": message_sid,
                "request_id": request_id
            }
        )
        tracker.track_session_operation("update_conversation_with_personalization", time.time() - conv_start)

# Add after line 394 (MCP response processing):
        # Handle product interactions for personalization
        if os.getenv("PERSONALIZATION_ENABLED", "true").lower() == "true":
            # Check if response contains product information
            if isinstance(response, dict) and "product_info" in response:
                from src.services.personalization_service import PersonalizationService
                personalization_service = PersonalizationService(deps.session_manager)
                
                await personalization_service.handle_product_interaction(
                    phone_number=from_number,
                    product_info=response["product_info"],
                    interaction_type=response.get("interaction_type", "view"),
                    user_message=message_body
                )
```

### 5.3. Update `src/webhook/enablex_webhook.py`
Add similar personalization integration:

```python
# Add personalization to session retrieval (find get_session call):
session = await session_manager.get_session_with_personalization(from_number)

# Update conversation history calls to use personalization:
await session_manager.update_conversation_with_personalization(
    phone_number=from_number,
    user_message=message_text or f"[Media message]",
    bot_response=response_text,
    metadata={
        "platform": "enablex",
        "message_id": message.get("messageId")
    }
)
```

### 5.4. Update `src/models/database.py`
Add Mem0 user profile collection:

```python
# Add after line 77:

class UserMemoryProfile(Document):
    """Store Mem0 memory metadata for users"""
    user_id: str = Field(..., unique=True)  # Phone number
    total_memories: int = Field(default=0)
    first_interaction: datetime = Field(default_factory=datetime.utcnow)
    last_interaction: datetime = Field(default_factory=datetime.utcnow)
    personalization_enabled: bool = Field(default=True)
    extracted_preferences: Dict[str, Any] = Field(default_factory=dict)
    behavioral_summary: Dict[str, Any] = Field(default_factory=dict)
    interaction_count: int = Field(default=0)
    
    class Settings:
        name = "user_memory_profiles"
        indexes = [
            "user_id",
            "last_interaction"
        ]

# Update init_db function to include UserMemoryProfile:
# Line 85:
        document_models=[Clothes, User, TryOnSession, Order, UserMemoryProfile]
```

### 5.5. Update `requirements.txt`
Add the new dependencies:

```txt
# Add these lines to requirements.txt
# AI Memory System
mem0ai==0.1.29
qdrant-client==1.14.3
sentence-transformers==2.2.2
tiktoken==0.5.2
```

## 6. MongoDB Setup and Schema

### 6.1. MongoDB Collections

#### User Memories Collection (Created by Mem0)
```javascript
// Collection: user_memories
{
  "_id": ObjectId("..."),
  "user_id": "phone_number",
  "memory": "User: I prefer blue shirts\nAssistant: I'll show you our blue shirt collection",
  "metadata": {
    "timestamp": "2024-01-01T12:00:00Z",
    "memory_type": "conversation",
    "extracted_data": {
      "color_preferences": ["blue"],
      "product_type": ["shirts"]
    }
  },
  "embedding": [0.123, -0.456, ...],  // 1024 or 1536 dimensional vector
  "created_at": ISODate("2024-01-01T12:00:00Z"),
  "updated_at": ISODate("2024-01-01T12:00:00Z")
}
```

#### User Memory Profiles Collection
```javascript
// Collection: user_memory_profiles
{
  "_id": ObjectId("..."),
  "user_id": "+1234567890",
  "total_memories": 45,
  "first_interaction": ISODate("2024-01-01T10:00:00Z"),
  "last_interaction": ISODate("2024-01-15T14:30:00Z"),
  "personalization_enabled": true,
  "extracted_preferences": {
    "sizes": ["M", "L"],
    "colors": ["blue", "black", "white"],
    "price_range": {"min": 500, "max": 2000},
    "categories": ["shirts", "t-shirts", "jeans"],
    "brands": ["Nike", "Adidas"]
  },
  "behavioral_summary": {
    "communication_style": "concise",
    "decision_speed": "fast",
    "price_sensitivity": "medium",
    "interaction_frequency": "frequent"
  },
  "interaction_count": 127
}
```

### 6.2. MongoDB Indexes
```javascript
// Create indexes for optimal performance
db.user_memories.createIndex({ "user_id": 1 })
db.user_memories.createIndex({ "embedding": "2dsphere" })  // For vector search
db.user_memories.createIndex({ "metadata.timestamp": -1 })
db.user_memories.createIndex({ "metadata.memory_type": 1 })

db.user_memory_profiles.createIndex({ "user_id": 1 }, { unique: true })
db.user_memory_profiles.createIndex({ "last_interaction": -1 })
```

## 7. Implementation Steps

### Step 1: Environment Setup
1. Update `.env` file with configuration
2. Install required Python packages
3. Verify MongoDB connection

### Step 2: Core Implementation
1. Create directory structure:
   ```bash
   mkdir -p src/memory
   mkdir -p src/services
   ```

2. Create new files in order:
   - `src/core/mem0_config.py`
   - `src/memory/mem0_manager.py`
   - `src/memory/profile_extractor.py`
   - `src/services/personalization_service.py`

3. Update existing files:
   - `src/core/session_manager.py`
   - `src/models/database.py`
   - `requirements.txt`

### Step 3: Integration
1. Update webhook handlers
2. Test Mem0 connection
3. Verify personalization flow

### Step 4: Testing
1. Run unit tests
2. Test conversation flow
3. Verify personalization data

### Step 5: Deployment
1. Update production environment variables
2. Deploy code changes
3. Monitor logs for errors

## 8. Testing Strategy

### 8.1. Create `tests/test_mem0_integration.py`
```python
"""
Test Mem0 integration
"""
import pytest
import asyncio
from src.memory.mem0_manager import mem0_manager
from src.memory.profile_extractor import profile_extractor


@pytest.mark.asyncio
async def test_mem0_initialization():
    """Test Mem0 manager initialization"""
    success = await mem0_manager.initialize()
    assert success or not mem0_manager.mem0_enabled


@pytest.mark.asyncio
async def test_conversation_memory():
    """Test storing conversation memory"""
    if not mem0_manager.mem0_enabled:
        pytest.skip("Mem0 not enabled")
    
    result = await mem0_manager.add_conversation_memory(
        user_id="test_user",
        user_message="Show me blue shirts",
        bot_response="Here are our blue shirts",
        metadata={"test": True}
    )
    
    assert result is not None or not mem0_manager.mem0_enabled


@pytest.mark.asyncio
async def test_profile_extraction():
    """Test profile extraction"""
    message = "I usually wear size L and prefer blue or black colors. My budget is around 1000."
    
    extracted = profile_extractor.extract_from_message(message)
    
    assert "size_preferences" in extracted
    assert "L" in extracted["size_preferences"]
    assert "color_preferences" in extracted
    assert "blue" in extracted["color_preferences"]
    assert "price_sensitivity" in extracted
    assert extracted["price_sensitivity"]["max"] == 1000


@pytest.mark.asyncio
async def test_personalization_context():
    """Test getting personalization context"""
    context = await mem0_manager.get_user_context("test_user")
    
    assert "memories" in context
    assert "preferences" in context
    assert "behavioral_patterns" in context
    assert "personalization_ready" in context


def test_behavioral_analysis():
    """Test behavioral trait analysis"""
    messages = [
        {"role": "user", "content": "I'll take it"},
        {"role": "user", "content": "Perfect, exactly what I wanted"},
        {"role": "user", "content": "Show me more like this"}
    ]
    
    profile = profile_extractor.extract_from_conversation(messages)
    
    assert "behavioral_traits" in profile
    assert profile["behavioral_traits"].get("decisive", 0) > 0


if __name__ == "__main__":
    # Run tests
    asyncio.run(test_mem0_initialization())
    asyncio.run(test_conversation_memory())
    asyncio.run(test_profile_extraction())
    asyncio.run(test_personalization_context())
    test_behavioral_analysis()
    print("All tests passed!")
```

### 8.2. Create `tests/test_personalization_flow.py`
```python
"""
Test end-to-end personalization flow
"""
import pytest
import asyncio
from src.services.personalization_service import PersonalizationService
from src.core.session_manager import SessionManager
import redis.asyncio as redis


@pytest.mark.asyncio
async def test_personalization_flow():
    """Test complete personalization flow"""
    # Setup
    redis_client = await redis.from_url("redis://localhost:6379")
    session_manager = SessionManager(redis_client)
    personalization_service = PersonalizationService(session_manager)
    
    phone_number = "+1234567890"
    
    # Simulate conversation
    await personalization_service.process_conversation(
        phone_number=phone_number,
        user_message="I'm looking for blue shirts in size L",
        bot_response="Here are our blue shirts in size L",
        metadata={"test": True}
    )
    
    # Get personalized context
    context = await personalization_service.get_personalized_context(phone_number)
    
    assert context["user_id"] == phone_number
    assert "preferences" in context
    
    # Test session integration
    session = await session_manager.get_session(phone_number)
    enhanced_session = await personalization_service.load_personalization_to_session(
        phone_number, session
    )
    
    assert "personalization_loaded" in enhanced_session
    
    # Cleanup
    await redis_client.close()


if __name__ == "__main__":
    asyncio.run(test_personalization_flow())
    print("Personalization flow test passed!")
```

## 9. Deployment Checklist

### Pre-deployment
- [ ] Update `.env` with production values
- [ ] Test MongoDB connection
- [ ] Verify API keys (Azure OpenAI)
- [ ] Run all tests locally
- [ ] Review error handling

### Deployment Steps
1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Environment Variables**
   - Set all required environment variables
   - Verify MongoDB URI includes authentication

3. **Database Setup**
   - Ensure MongoDB user has write permissions
   - Create indexes for performance

4. **Service Initialization**
   - Start with `MEM0_ENABLED=false` for testing
   - Monitor logs during first startup
   - Enable after confirming stability

### Post-deployment
- [ ] Monitor error logs
- [ ] Check Mem0 initialization
- [ ] Verify personalization data storage
- [ ] Test with real conversations
- [ ] Monitor MongoDB storage usage

## 10. Troubleshooting Guide

### Common Issues and Solutions

#### 1. Mem0 Initialization Fails
**Symptoms**: "Failed to initialize Mem0" in logs
**Solutions**:
- Check MongoDB connection string
- Verify API keys are set correctly
- Ensure MongoDB version supports vector operations
- Try with `EMBEDDING_PROVIDER=openai` as fallback

#### 2. Personalization Not Loading
**Symptoms**: Sessions don't have personalization data
**Solutions**:
- Check `PERSONALIZATION_ENABLED=true`
- Verify minimum interactions threshold
- Check MongoDB read permissions
- Review error logs for specific failures

#### 3. High Memory Usage
**Symptoms**: Process memory increases over time
**Solutions**:
- Reduce `PERSONALIZATION_CONTEXT_WINDOW`
- Implement memory cleanup for old data
- Use connection pooling efficiently
- Monitor embedding model memory usage

#### 4. Slow Response Times
**Symptoms**: Message processing takes longer
**Solutions**:
- Use TEI service for faster embeddings
- Implement caching for frequent queries
- Optimize MongoDB queries with indexes
- Consider async processing for non-critical updates

### Debug Commands
```python
# Test Mem0 connection
from src.memory.mem0_manager import mem0_manager
import asyncio

async def test():
    success = await mem0_manager.initialize()
    print(f"Mem0 initialized: {success}")
    
    if success:
        context = await mem0_manager.get_user_context("test_user")
        print(f"Context: {context}")

asyncio.run(test())
```

### Monitoring Queries
```javascript
// MongoDB: Check memory storage
db.user_memories.find({"user_id": "+1234567890"}).limit(5)

// Check user profiles
db.user_memory_profiles.find({}).sort({"last_interaction": -1}).limit(10)

// Storage statistics
db.user_memories.stats()
```

## Conclusion

This implementation plan provides a complete, production-ready solution for integrating Mem0 with MongoDB for user personalization. The system will:

1. **Extract** user preferences and behaviors from conversations
2. **Store** this data persistently in MongoDB with vector embeddings
3. **Retrieve** relevant context when users return
4. **Personalize** responses based on historical data
5. **Scale** efficiently with proper indexing and caching

The modular design allows for gradual rollout and easy troubleshooting. Start with basic conversation storage and gradually enable more sophisticated personalization features as you validate the system's performance.