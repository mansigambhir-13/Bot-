"""
Mem0 Configuration for Azure OpenAI with flexible embedding options
"""

import os
import json
import logging
import asyncio
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from mem0 import Memory
try:
    from mem0 import AsyncMemory
except ImportError:
    AsyncMemory = None
from src.core.mem0_custom_config import CUSTOM_FACT_EXTRACTION_PROMPT, CUSTOM_UPDATE_MEMORY_PROMPT

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# Log AsyncMemory availability after logger is initialized
if AsyncMemory is None:
    logger.error("AsyncMemory not available in this version of mem0. Please upgrade mem0ai to version 0.1.33 or higher.")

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


def get_embedding_dimensions() -> int:
    """Get embedding dimensions based on provider and model"""
    if EMBEDDING_PROVIDER == "huggingface":
        return HUGGINGFACE_EMBEDDING_DIMS
    elif EMBEDDING_PROVIDER == "azure_openai":
        if "text-embedding-3-large" in AZURE_OPENAI_EMBEDDING_MODEL:
            return 3072
        elif "text-embedding-3-small" in AZURE_OPENAI_EMBEDDING_MODEL:
            return 1536
        else:
            return 1536  # Default for ada-002
    else:
        # OpenAI defaults
        if "text-embedding-3-large" in OPENAI_EMBEDDING_MODEL:
            return 3072
        elif "text-embedding-3-small" in OPENAI_EMBEDDING_MODEL:
            return 1536
        else:
            return 1536  # Default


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
        # Determine embedding dimensions based on model
        embedding_dims = 1536  # Default for ada-002
        if "text-embedding-3-large" in AZURE_OPENAI_EMBEDDING_MODEL:
            embedding_dims = 3072
        elif "text-embedding-3-small" in AZURE_OPENAI_EMBEDDING_MODEL:
            embedding_dims = 1536
            
        return {
            "provider": "azure_openai",
            "config": {
                "model": AZURE_OPENAI_EMBEDDING_MODEL,
                "embedding_dims": embedding_dims,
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
    """Get complete mem0 configuration with custom prompts"""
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
            "provider": "qdrant",
            "config": {
                "collection_name": MEM0_COLLECTION_NAME,
                "path": "./qdrant_test_data" if os.getenv("TEST_MODE") == "true" else "./qdrant_data",  # Use test path in test mode
                "embedding_model_dims": get_embedding_dimensions()
            }
        },
        "custom_fact_extraction_prompt": CUSTOM_FACT_EXTRACTION_PROMPT,
        "custom_update_memory_prompt": CUSTOM_UPDATE_MEMORY_PROMPT,
        "version": "v1.1"  # Mem0 version
    }
    
    return config


def create_memory() -> Optional[Memory]:
    """Create and return Memory instance"""
    try:
        # Validate configuration
        if not all([AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT, MONGODB_URI]):
            logger.error("Missing required configuration for Mem0")
            logger.error(f"AZURE_OPENAI_API_KEY: {'Set' if AZURE_OPENAI_API_KEY else 'Missing'}")
            logger.error(f"AZURE_OPENAI_ENDPOINT: {'Set' if AZURE_OPENAI_ENDPOINT else 'Missing'}")
            logger.error(f"AZURE_OPENAI_DEPLOYMENT: {'Set' if AZURE_OPENAI_DEPLOYMENT else 'Missing'}")
            logger.error(f"MONGODB_URI: {'Set' if MONGODB_URI else 'Missing'}")
            return None
        
        config = get_mem0_config()
        
        # Log embedding configuration details
        embedding_model = "Unknown"
        embedding_dims = get_embedding_dimensions()
        
        if EMBEDDING_PROVIDER == "huggingface":
            embedding_model = HUGGINGFACE_MODEL
        elif EMBEDDING_PROVIDER == "azure_openai":
            embedding_model = f"Azure OpenAI {AZURE_OPENAI_EMBEDDING_MODEL}"
        elif EMBEDDING_PROVIDER == "openai":
            embedding_model = f"OpenAI {OPENAI_EMBEDDING_MODEL}"
            
        logger.info(f"Initializing Mem0 with {EMBEDDING_PROVIDER} embeddings")
        logger.info(f"Embedding model: {embedding_model} ({embedding_dims} dimensions)")
        logger.debug(f"Mem0 config: {json.dumps(config, indent=2)}")
        
        # Create memory instance
        memory = Memory.from_config(config)
        logger.info("Mem0 instance created successfully")
        
        # Test connection
        try:
            logger.info("Testing Mem0 connection...")
            test_result = memory.get_all(user_id="__test__", limit=1)
            logger.info(f"Mem0 connection test successful, result type: {type(test_result)}")
            logger.debug(f"Test result raw: {test_result}")
            if test_result:
                if isinstance(test_result, list):
                    logger.debug(f"Test result is list with {len(test_result)} items")
                    if len(test_result) > 0:
                        logger.debug(f"First item type: {type(test_result[0])}")
                        logger.debug(f"First item: {test_result[0]}")
                elif isinstance(test_result, dict):
                    logger.debug(f"Test result is dict with keys: {list(test_result.keys())}")
                else:
                    logger.debug(f"Test result is {type(test_result)}: {test_result}")
        except Exception as e:
            logger.warning(f"Mem0 connection test failed: {e}")
            import traceback
            logger.warning(traceback.format_exc())
        
        return memory
        
    except Exception as e:
        logger.error(f"Failed to initialize Mem0: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return None


async def create_async_memory() -> Optional[Any]:
    """Create and return AsyncMemory instance"""
    if AsyncMemory is None:
        logger.error("AsyncMemory not available. Please install mem0ai>=0.1.33")
        raise ImportError("AsyncMemory not available. Please install mem0ai>=0.1.33")
    
    try:
        # Validate configuration
        if not all([AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT, MONGODB_URI]):
            logger.error("Missing required configuration for Mem0")
            return None
        
        config = get_mem0_config()
        
        logger.info(f"Initializing Mem0 AsyncMemory with {EMBEDDING_PROVIDER} embeddings")
        
        # Create async memory instance - check if from_config is async
        if asyncio.iscoroutinefunction(AsyncMemory.from_config):
            async_memory = await AsyncMemory.from_config(config)
        else:
            async_memory = AsyncMemory.from_config(config)
        logger.info("Mem0 AsyncMemory instance created successfully")
        
        # Wrap with our safe wrapper to handle known issues
        from src.memory.mem0_wrapper import SafeAsyncMemory
        safe_async_memory = SafeAsyncMemory(async_memory)
        logger.info("Wrapped AsyncMemory with SafeAsyncMemory to handle known issues")
        
        return safe_async_memory
        
    except Exception as e:
        logger.error(f"Failed to initialize AsyncMemory: {e}")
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