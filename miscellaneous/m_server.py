#!/usr/bin/env python3
"""
Enhanced Clothing Try-On MCP Server with Beauty Consultation
Provides tools for virtual try-on, beauty consultation, and order processing
"""

# Add the project root to Python path for imports
import os
import sys
# Get the project root directory (two levels up from this file)
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Import asyncio first
import asyncio
import json
from typing import Dict, Any, List, Optional, Union
from contextlib import asynccontextmanager
from dataclasses import dataclass
import logging
from datetime import datetime, timezone
import time
import functools
import uuid
import httpx
import base64

# Configure logging first
logging.basicConfig(    
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('clothing_tryon_server.log', mode='a')
    ]
)

# Disable verbose pymongo logging
logging.getLogger('pymongo').setLevel(logging.WARNING)
logging.getLogger('pymongo.topology').setLevel(logging.WARNING)
logging.getLogger('pymongo.connection').setLevel(logging.WARNING)
logging.getLogger('pymongo.server').setLevel(logging.WARNING)
logging.getLogger('pymongo.pool').setLevel(logging.WARNING)
logging.getLogger('pymongo.command').setLevel(logging.WARNING)
logging.getLogger('pymongo.serverSelection').setLevel(logging.WARNING)
logging.getLogger('motor').setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

# Try to import MongoDB, but don't fail if not available
try:
    from src.models.mongodb_wrapper import MongoDB
    MONGODB_AVAILABLE = True
except ImportError as e:
    logger.warning(f"MongoDB import failed: {e}. Some features will be limited.")
    MONGODB_AVAILABLE = False
    MongoDB = None

# MCP SDK imports
from mcp.server.fastmcp import FastMCP

# Import service modules
from src.services.tryon_service import TryOnService
from src.services.image_service import ImageService

# Add performance tracking decorator
def log_execution_time(func):
    """Decorator to log function execution time"""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        func_name = func.__name__
        try:
            result = await func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.info(f"Tool '{func_name}' completed in {execution_time:.3f}s")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Tool '{func_name}' failed after {execution_time:.3f}s: {str(e)}", exc_info=True)
            raise
    return wrapper

# Server context for dependency management
@dataclass
class ServerDependencies:
    """Shared dependencies for the MCP server"""
    mongodb: Optional[Any]  # MongoDB or None
    tryon_service: Optional[TryOnService] = None
    image_service: Optional[ImageService] = None
    
    def __post_init__(self):
        """Initialize dependencies after creation"""
        logger.info("Server dependencies initialized")
        logger.debug(f"MongoDB instance: {self.mongodb if self.mongodb else 'Not available'}")

# Create MCP server instance
mcp = FastMCP(
    "enhanced-clothing-beauty-mcp",
    version="1.0.0"
)

# Global dependencies instance
dependencies: Optional[ServerDependencies] = None

# Initialize dependencies at module level
def initialize_dependencies():
    """Initialize server dependencies at startup"""
    global dependencies
    mongodb_instance = None
    
    if MONGODB_AVAILABLE:
        try:
            mongodb_instance = MongoDB()
            if mongodb_instance.connect_sync():
                logger.info("MongoDB connected successfully")
            else:
                logger.warning("Failed to connect to MongoDB")
                mongodb_instance = None
        except Exception as e:
            logger.error(f"Error initializing MongoDB: {e}")
            mongodb_instance = None
    
    # Initialize services
    try:
        tryon_service = TryOnService()
        image_service = ImageService()
        
        dependencies = ServerDependencies(
            mongodb=mongodb_instance,
            tryon_service=tryon_service,
            image_service=image_service
        )
        logger.info("All dependencies initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing services: {e}")
        dependencies = ServerDependencies(mongodb=mongodb_instance)

# Initialize immediately when module loads
initialize_dependencies()

@asynccontextmanager
async def lifespan(mcp: FastMCP):
    """Manage server lifecycle"""
    global dependencies
    logger.info("="*60)
    logger.info("ENHANCED CLOTHING & BEAUTY MCP SERVER STARTING")
    logger.info(f"Python version: {sys.version}")
    logger.info(f"Working directory: {os.getcwd()}")
    logger.info("="*60)
    
    try:
        # Check if dependencies are already initialized
        if dependencies:
            logger.info(f"Dependencies status: MongoDB={'Available' if dependencies.mongodb else 'Not available'}")
        else:
            # Re-initialize if needed
            initialize_dependencies()
        
        # Ensure dependencies exist
        if not dependencies:
            logger.warning("Dependencies not initialized, creating minimal dependencies")
            dependencies = ServerDependencies(mongodb=None)
        
        logger.info("Server ready to accept connections")
        yield
    except Exception as e:
        logger.error(f"Error during server lifecycle: {str(e)}", exc_info=True)
        raise
    finally:
        logger.info("Shutting down Enhanced Clothing & Beauty MCP Server...")
        # Close MongoDB connection if available
        if dependencies and dependencies.mongodb:
            try:
                dependencies.mongodb.close_connection_sync()
            except Exception as e:
                logger.error(f"Error closing MongoDB connection: {e}")
        logger.info("Server shutdown complete")

# Apply lifespan to server
mcp.lifespan = lifespan

# ========================================
# EXISTING CLOTHING TOOLS (Keep as-is)
# ========================================

@mcp.tool()
@log_execution_time
async def virtual_tryon(
    user_phone: str,
    user_image_url: str,
    product_image_url: str,
    category: str = "upper",
    product_sku: Optional[str] = None
) -> Dict[str, Any]:
    """
    Process virtual try-on with user photo and clothing item.
    
    Args:
        user_phone: User's phone number
        user_image_url: URL of user's photo
        product_image_url: URL of the product image
        category: Clothing category (e.g., tshirt, shirt, dress)
        product_sku: Optional SKU of the product
    
    Returns:
        Dictionary containing generated image URL and processing status
    """
    logger.info(f"Processing try-on for user {user_phone}, category: {category}")
    
    try:
        if not dependencies or not dependencies.tryon_service:
            logger.error("TryOn service not initialized")
            return {
                "error": True,
                "message": "Try-on service is not available"
            }
        
        # Use the product image URL directly - it should be a full E2E URL from MongoDB
        processed_product_url = product_image_url
        
        # If somehow we get a relative path, we need to fetch the actual E2E URL from MongoDB
        if product_image_url.startswith("/cloths_image/") or not product_image_url.startswith("http"):
            logger.warning(f"Product image URL is not a full HTTP URL: {product_image_url}")
            logger.info("This should not happen - product URLs should come from MongoDB with full E2E URLs")
            return {
                "success": False,
                "error": "Product image URL must be a full HTTP URL from the clothing catalog"
            }
        
        logger.info(f"Using E2E product image URL: {processed_product_url}")
        
        # Process try-on with phone number for S3 storage
        result = await dependencies.tryon_service.process_tryon(
            user_image_url=user_image_url,
            product_image_url=processed_product_url,
            category=category,
            phone_number=user_phone
        )
        
        if result["success"]:
            # Store try-on session in MongoDB if available
            if dependencies.mongodb and product_sku:
                try:
                    # Store in MongoDB (sync call wrapped in asyncio)
                    await asyncio.to_thread(
                        dependencies.mongodb.store_tryon_session_sync,
                        user_phone=user_phone,
                        product_sku=product_sku,
                        user_image_url=user_image_url,
                        product_image_url=processed_product_url,
                        generated_image_url=result["generated_image_url"]
                    )
                    logger.info(f"Try-on session stored for {user_phone}")
                except Exception as e:
                    logger.error(f"Failed to store try-on session: {e}")
            
            return {
                "success": True,
                "generated_image_url": result["generated_image_url"],
                "processing_time": result.get("processing_time", 0),
                "message": "Virtual try-on completed successfully"
            }
        else:
            return {
                "error": True,
                "message": result.get("error", "Try-on processing failed")
            }
            
    except Exception as e:
        logger.error(f"Error in virtual try-on: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Virtual try-on failed: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def get_cloth_product(
    category: Optional[str] = None,
    max_price: Optional[float] = None,
    include_images: bool = True
) -> Dict[str, Any]:
    """
    Fetch clothes from the collection with optional filters.
    
    Args:
        category: Optional category filter (e.g., "tshirt", "shirt", "dress")
        max_price: Optional maximum price filter
        include_images: Whether to include image URLs (default: True)
    
    Returns:
        Dictionary containing list of clothes with their details and images
    """
    logger.info(f"Fetching clothes - category: {category}, max_price: {max_price}")
    
    try:
        if not dependencies or not dependencies.mongodb:
            logger.error("MongoDB not available")
            return {
                "error": True,
                "message": "Database connection not available"
            }
        
        # Build query filter
        query_filter = {}
        if category:
            query_filter["category"] = category.lower()
        if max_price:
            query_filter["price"] = {"$lte": max_price}
        
        # Fetch clothes from MongoDB directly using async
        try:
            from motor.motor_asyncio import AsyncIOMotorClient
            # Load environment variables
            from dotenv import load_dotenv
            load_dotenv()
            
            mongo_uri = os.getenv("MONGODB_URI")
            if not mongo_uri:
                raise ValueError("MONGODB_URI environment variable is required")
            db_name = os.getenv("DB_NAME", "Onestep")
            
            logger.info(f"MongoDB URI: {mongo_uri[:30]}...")
            
            # Create async connection
            client = AsyncIOMotorClient(mongo_uri)
            db = client[db_name]
            clothes_collection = db["cloths_collection_clothes"]
            
            logger.info(f"Connected to DB: {db_name}, Collection: cloths_collection_clothes")
            logger.info(f"Query filter: {query_filter}")
            
            # Fetch documents
            cursor = clothes_collection.find(query_filter)
            clothes_list = await cursor.to_list(length=None)
            
            logger.info(f"Raw query returned {len(clothes_list)} documents")
            
            # Convert ObjectId to string
            for item in clothes_list:
                if "_id" in item:
                    item["_id"] = str(item["_id"])
            
            client.close()
            
        except Exception as e:
            logger.error(f"Failed to fetch from MongoDB: {e}")
            clothes_list = []
        
        # The main_image_url field already contains full E2E URLs from MongoDB
        # No need to process local file paths - just use the URLs directly
        for item in clothes_list:
            if include_images and "main_image_url" in item:
                # Log the E2E URL for debugging
                logger.info(f"Item {item.get('sku', 'N/A')} has E2E URL: {item['main_image_url']}")
                
                # Ensure the URL is a full HTTP URL (should be from E2E)
                if not item["main_image_url"].startswith("http"):
                    logger.warning(f"Item {item.get('sku', 'N/A')} has non-HTTP URL: {item['main_image_url']}")
        
        logger.info(f"Found {len(clothes_list)} clothes items")
        
        return {
            "success": True,
            "count": len(clothes_list),
            "clothes": clothes_list,
            "message": f"Found {len(clothes_list)} items"
        }
        
    except Exception as e:
        logger.error(f"Error fetching clothes: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to fetch clothes: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def place_order(
    phone_number: str,
    items: List[Dict[str, Any]],
    delivery_address: str,
    contact_info: Dict[str, str],
    notes: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a new order using the external order API.
    
    Args:
        phone_number: User's phone number
        items: List of items to order
        delivery_address: Delivery address
        contact_info: Contact information
        notes: Optional order notes
    
    Returns:
        Dictionary containing order_id and status
    """
    logger.info(f"Creating order for {phone_number} with {len(items)} items")
    
    try:
        if not items:
            return {
                "error": True,
                "message": "Order must contain at least one item"
            }
        
        # For now, we'll process only the first item and use hardcoded values as requested
        # In production, this should handle multiple items properly
        first_item = items[0]
        
        # Validate required fields for the first item
        required_fields = ['sku', 'name']
        missing = [f for f in required_fields if f not in first_item]
        if missing:
            return {
                "error": True,
                "message": f"Item missing required fields: {missing}"
            }
        
        # Prepare API request payload
        # Using hardcoded values as requested
        api_payload = {
            "mobile_no": phone_number,
            "name": "Yathrath",  # Hardcoded as requested
            "address": "Delhi",  # Hardcoded as requested
            "product_sku": first_item['sku'],
            "product_details": first_item['name'],
            "quantity": 1  # Hardcoded as requested
        }
        
        logger.info(f"Sending order to API with payload: {api_payload}")
        
        # Make API request using httpx
        import httpx
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    "https://cc-orders.customerconnect.site/api/v1/orders/",
                    json=api_payload,
                    headers={
                        "accept": "application/json",
                        "Content-Type": "application/json"
                    },
                    timeout=30.0
                )
                
                logger.info(f"API response status: {response.status_code}")
                logger.info(f"API response body: {response.text}")
                
                if response.status_code == 201:
                    # Parse successful response
                    order_data = response.json()
                    order_id = order_data.get("id", str(uuid.uuid4()))
                    
                    # Update session with last order info
                    try:
                        import redis
                        redis_config = {
                            'host': os.getenv('REDIS_HOST', 'localhost'),
                            'port': int(os.getenv('REDIS_PORT', 6379)),
                            'db': int(os.getenv('REDIS_DB', 0))
                        }
                        
                        redis_client = redis.Redis(
                            host=redis_config['host'],
                            port=redis_config['port'],
                            db=redis_config['db'],
                            decode_responses=True
                        )
                        
                        session_key = f"session:{phone_number}"
                        session_data_str = redis_client.get(session_key)
                        
                        if session_data_str:
                            session_data = json.loads(session_data_str)
                        else:
                            session_data = {"phone_number": phone_number}
                        
                        # Calculate total amount if price is available
                        total_amount = first_item.get('price', 0) * api_payload['quantity']
                        
                        session_data["last_order"] = {
                            "order_id": order_id,
                            "total_amount": total_amount,
                            "items_count": 1,  # Since we're only processing one item
                            "created_at": order_data.get("created_at", datetime.now(timezone.utc).isoformat()),
                            "payment_status": "pending",
                            "payment_link_id": None,
                            "payment_link_url": None
                        }
                        
                        session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
                        redis_client.setex(
                            session_key,
                            session_ttl,
                            json.dumps(session_data)
                        )
                        logger.info(f"Updated session with order info for {phone_number}")
                        
                    except Exception as e:
                        logger.error(f"Failed to update session with order info: {e}")
                    
                    return {
                        "success": True,
                        "order_id": order_id,
                        "api_order_id": order_data.get("id"),
                        "created_at": order_data.get("created_at"),
                        "total_amount": total_amount if 'total_amount' in locals() else 0,
                        "items_count": 1,
                        "status": "pending",
                        "message": f"Order {order_id} created successfully",
                        "order_details": order_data
                    }
                    
                elif response.status_code == 422:
                    # Validation error
                    error_detail = response.json()
                    return {
                        "error": True,
                        "message": f"Validation error: {error_detail}"
                    }
                    
                elif response.status_code == 400:
                    # Bad request
                    error_detail = response.json()
                    return {
                        "error": True,
                        "message": f"Bad request: {error_detail.get('detail', 'Unknown error')}"
                    }
                    
                else:
                    # Other error
                    return {
                        "error": True,
                        "message": f"API request failed with status {response.status_code}: {response.text}"
                    }
                    
            except httpx.TimeoutException:
                logger.error("API request timed out")
                return {
                    "error": True,
                    "message": "Order API request timed out. Please try again."
                }
            except httpx.RequestError as e:
                logger.error(f"API request error: {e}")
                return {
                    "error": True,
                    "message": f"Failed to connect to order API: {str(e)}"
                }
        
    except Exception as e:
        logger.error(f"Error creating order: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Order creation failed: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def update_session(
    phone_number: str,
    updates: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Update user session data in Redis.
    
    Args:
        phone_number: User's phone number
        updates: Dictionary of session data to update
    
    Returns:
        Dictionary containing update status
    """
    logger.info(f"Updating session for {phone_number} with {len(updates)} fields")
    
    try:
        import redis
        
        # Connect to Redis
        redis_config = {
            'host': os.getenv('REDIS_HOST', 'localhost'),
            'port': int(os.getenv('REDIS_PORT', 6379)),
            'db': int(os.getenv('REDIS_DB', 0))
        }
        
        redis_client = redis.Redis(
            host=redis_config['host'],
            port=redis_config['port'],
            db=redis_config['db'],
            decode_responses=True
        )
        
        # Get current session
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        if session_data_str:
            session_data = json.loads(session_data_str)
            logger.debug(f"Found existing session with {len(session_data)} keys")
        else:
            # Create new session if it doesn't exist
            logger.info(f"Creating new session for {phone_number}")
            session_data = {
                "phone_number": phone_number,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
        
        # Apply updates
        for key, value in updates.items():
            session_data[key] = value
            logger.debug(f"Updated {key}")
        
        session_data["last_updated"] = datetime.now(timezone.utc).isoformat()
        
        # Save back to Redis with TTL
        session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))  # 1 hour default
        redis_client.setex(
            session_key,
            session_ttl,
            json.dumps(session_data)
        )
        
        logger.info(f"Successfully updated {len(updates)} fields for {phone_number}")
        
        return {
            "success": True,
            "phone_number": phone_number,
            "updated_fields": list(updates.keys()),
            "message": f"Successfully updated {len(updates)} fields in session",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error updating session: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Session update failed: {str(e)}"
        }

# ========================================
# NEW BEAUTY CONSULTATION TOOLS
# ========================================

@mcp.tool()
@log_execution_time
async def beauty_consultation(
    phone_number: str,
    user_query: str,
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Process beauty consultation queries by providing context and previous history.
    The actual AI response will be generated by the main LLM in the client.
    
    Args:
        phone_number: User's phone number for session tracking
        user_query: User's beauty-related question or request
        context: Optional context from previous conversations
    
    Returns:
        Dictionary containing beauty consultation context and history for LLM processing
    """
    logger.info(f"Processing beauty consultation for {phone_number}")
    
    try:
        # Get previous beauty consultation history from Redis
        import redis
        redis_config = {
            'host': os.getenv('REDIS_HOST', 'localhost'),
            'port': int(os.getenv('REDIS_PORT', 6379)),
            'db': int(os.getenv('REDIS_DB', 0))
        }
        
        redis_client = redis.Redis(
            host=redis_config['host'],
            port=redis_config['port'],
            db=redis_config['db'],
            decode_responses=True
        )
        
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        previous_consultations = []
        face_analysis_data = None
        
        if session_data_str:
            session_data = json.loads(session_data_str)
            previous_consultations = session_data.get("beauty_consultations", [])
            face_analysis_data = session_data.get("face_analysis", {}).get("analysis")
        
        # Analyze query type to provide relevant context
        query_lower = user_query.lower()
        query_type = "general"
        relevant_brands = []
        
        if any(word in query_lower for word in ["foundation", "base", "coverage"]):
            query_type = "foundation"
            relevant_brands = ["Lakme Absolute", "Maybelline Fit Me", "L'Oreal Paris", "Nykaa", "Sugar Cosmetics"]
        elif any(word in query_lower for word in ["lipstick", "lip", "color"]):
            query_type = "lipstick"
            relevant_brands = ["Sugar Cosmetics", "Lakme Enrich", "Maybelline", "Nykaa", "Colorbar"]
        elif any(word in query_lower for word in ["eye", "eyeshadow", "mascara", "eyeliner"]):
            query_type = "eye_makeup"
            relevant_brands = ["Sugar Cosmetics", "Lakme", "Maybelline", "Insight Cosmetics"]
        elif any(word in query_lower for word in ["skincare", "moisturizer", "cleanser", "serum"]):
            query_type = "skincare"
            relevant_brands = ["Himalaya", "Biotique", "Plum", "The Face Shop", "Innisfree"]
        elif any(word in query_lower for word in ["routine", "daily", "morning", "night"]):
            query_type = "routine"
        
        # Provide beauty knowledge base for the LLM to use
        beauty_knowledge = {
            "indian_brands": {
                "premium": ["Lakme", "Sugar Cosmetics", "Nykaa", "Forest Essentials"],
                "mid_range": ["Maybelline India", "L'Oreal Paris India", "Colorbar"],
                "budget_friendly": ["Insight Cosmetics", "Swiss Beauty", "Faces Canada"],
                "skincare": ["Himalaya", "Biotique", "Plum", "WOW Skin Science"]
            },
            "price_ranges": {
                "foundation": "₹400-₹1500",
                "lipstick": "₹300-₹1200", 
                "eyeshadow": "₹500-₹2000",
                "skincare": "₹200-₹1000"
            },
            "indian_skin_considerations": [
                "Indian climate requires long-lasting, sweat-proof formulas",
                "Look for products that work well with warm and olive undertones",
                "Consider humidity-resistant products for coastal areas",
                "SPF is essential for Indian sun exposure"
            ]
        }
        
        # Store consultation request in session
        try:
            if session_data_str:
                session_data = json.loads(session_data_str)
            else:
                session_data = {"phone_number": phone_number}
            
            # Add to beauty consultation history
            if "beauty_consultations" not in session_data:
                session_data["beauty_consultations"] = []
            
            session_data["beauty_consultations"].append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "query": user_query,
                "query_type": query_type
            })
            
            # Keep only last 5 consultations
            if len(session_data["beauty_consultations"]) > 5:
                session_data["beauty_consultations"] = session_data["beauty_consultations"][-5:]
            
            session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
            redis_client.setex(
                session_key,
                session_ttl,
                json.dumps(session_data)
            )
            
        except Exception as e:
            logger.error(f"Failed to store beauty consultation in session: {e}")
        
        return {
            "success": True,
            "query_type": query_type,
            "user_query": user_query,
            "face_analysis": face_analysis_data,
            "previous_consultations": previous_consultations[-3:],  # Last 3 for context
            "relevant_brands": relevant_brands,
            "beauty_knowledge": beauty_knowledge,
            "consultation_context": {
                "specialization": "Indian beauty market and climate",
                "persona": "Bella - Expert beauty consultant",
                "focus_areas": ["product recommendations", "application tips", "skin tone matching"]
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "Beauty consultation context prepared for LLM processing"
        }
        
    except Exception as e:
        logger.error(f"Error in beauty consultation: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Beauty consultation failed: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def analyze_face_features(
    phone_number: str,
    image_url: str
) -> Dict[str, Any]:
    """
    Prepare image for face analysis. The actual vision analysis will be done by the main LLM.
    
    Args:
        phone_number: User's phone number
        image_url: URL of the user's photo
    
    Returns:
        Dictionary containing image data and context for LLM vision analysis
    """
    logger.info(f"Preparing face analysis for {phone_number}")
    
    try:
        # Download and validate image
        async with httpx.AsyncClient() as client:
            response = await client.get(image_url, timeout=30.0)
            response.raise_for_status()
            image_data = response.content
        
        # Validate it's an image
        image_size = len(image_data)
        if image_size > 10 * 1024 * 1024:  # 10MB limit
            return {
                "error": True,
                "message": "Image file too large (max 10MB)"
            }
        
        # Check basic image headers
        is_valid_image = (
            image_data.startswith(b'\xff\xd8\xff') or  # JPEG
            image_data.startswith(b'\x89PNG\r\n\x1a\n') or  # PNG
            image_data.startswith(b'RIFF') and b'WEBP' in image_data[:12]  # WebP
        )
        
        if not is_valid_image:
            return {
                "error": True,
                "message": "Invalid image format. Please upload JPEG, PNG, or WebP."
            }
        
        # Encode image for vision analysis
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        # Prepare analysis context for LLM
        analysis_context = {
            "analysis_type": "beauty_face_analysis",
            "image_base64": image_base64,
            "image_url": image_url,
            "image_size_kb": round(image_size / 1024, 2),
            "analysis_guidelines": {
                "face_shape_options": ["oval", "round", "square", "heart", "diamond", "oblong"],
                "skin_tone_options": ["fair", "light", "medium", "olive", "tan", "dark"],
                "undertone_options": ["warm", "cool", "neutral"],
                "eye_shape_options": ["almond", "round", "hooded", "monolid", "upturned", "downturned"],
                "lip_shape_options": ["full", "thin", "heart", "bow", "wide", "small"]
            },
            "indian_beauty_context": {
                "common_skin_tones": ["wheatish", "dusky", "fair", "medium brown"],
                "climate_considerations": ["humidity", "heat", "monsoon"],
                "preferred_looks": ["natural glam", "traditional", "modern minimal"]
            }
        }
        
        # Store image analysis request in session
        try:
            import redis
            redis_config = {
                'host': os.getenv('REDIS_HOST', 'localhost'),
                'port': int(os.getenv('REDIS_PORT', 6379)),
                'db': int(os.getenv('REDIS_DB', 0))
            }
            
            redis_client = redis.Redis(
                host=redis_config['host'],
                port=redis_config['port'],
                db=redis_config['db'],
                decode_responses=True
            )
            
            session_key = f"session:{phone_number}"
            session_data_str = redis_client.get(session_key)
            
            if session_data_str:
                session_data = json.loads(session_data_str)
            else:
                session_data = {"phone_number": phone_number}
            
            # Store image info (without base64 to save space)
            session_data["face_analysis_request"] = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "image_url": image_url,
                "image_size_kb": round(image_size / 1024, 2),
                "status": "pending_analysis"
            }
            
            session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
            redis_client.setex(
                session_key,
                session_ttl,
                json.dumps(session_data)
            )
            
        except Exception as e:
            logger.error(f"Failed to store face analysis request in session: {e}")
        
        return {
            "success": True,
            "requires_vision_analysis": True,
            "analysis_context": analysis_context,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "Image prepared for face analysis. LLM will perform vision analysis."
        }
        
    except httpx.TimeoutException:
        logger.error("Image download timed out")
        return {
            "error": True,
            "message": "Failed to download image: Request timed out"
        }
    except httpx.RequestError as e:
        logger.error(f"Image download error: {e}")
        return {
            "error": True,
            "message": f"Failed to download image: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Error in face analysis preparation: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Face analysis preparation failed: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def get_beauty_products(
    category: Optional[str] = None,
    max_price: Optional[float] = None,
    skin_tone: Optional[str] = None,
    brand: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fetch beauty products from the JSON database with optional filters.
    
    Args:
        category: Optional category filter (foundation, lipstick, eyeshadow, skincare, etc.)
        max_price: Optional maximum price filter in INR
        skin_tone: Optional skin tone filter (fair, medium, dark, etc.)
        brand: Optional brand filter
    
    Returns:
        Dictionary containing list of beauty products with their details
    """
    logger.info(f"Fetching beauty products - category: {category}, max_price: {max_price}, skin_tone: {skin_tone}, brand: {brand}")
    
    try:
        # Try to load beauty products from JSON file
        beauty_products_file = os.path.join(
            os.path.dirname(__file__),
            "..",
            "data",
            "beauty_products.json"
        )
        
        # If the file doesn't exist, create a default one
        if not os.path.exists(beauty_products_file):
            logger.warning(f"Beauty products file not found at {beauty_products_file}, creating default file")
            
            # Ensure the data directory exists
            os.makedirs(os.path.dirname(beauty_products_file), exist_ok=True)
            
            # Create default beauty products data
            default_beauty_products = {
                "foundation": [
                    {
                        "id": "f1",
                        "product_name": "Lakme Absolute Matte Foundation",
                        "brand": "Lakme",
                        "price": 950,
                        "skin_tones": ["fair", "medium", "olive"],
                        "undertones": ["warm", "neutral"],
                        "coverage": "medium to full",
                        "finish": "matte",
                        "key_features": ["long-lasting", "oil-free", "SPF 16"],
                        "where_to_buy": ["Nykaa", "Amazon", "Lakme stores"],
                        "best_for": ["oily skin", "humid climate", "daily wear"],
                        "category": "foundation"
                    },
                    {
                        "id": "f2", 
                        "product_name": "Maybelline Fit Me Matte Foundation",
                        "brand": "Maybelline",
                        "price": 499,
                        "skin_tones": ["fair", "medium", "tan", "dark"],
                        "undertones": ["warm", "cool", "neutral"],
                        "coverage": "medium",
                        "finish": "natural matte",
                        "key_features": ["lightweight", "non-comedogenic", "broad shade range"],
                        "where_to_buy": ["Nykaa", "Amazon", "local stores"],
                        "best_for": ["all skin types", "beginners", "everyday use"],
                        "category": "foundation"
                    },
                    {
                        "id": "f3",
                        "product_name": "Sugar Cosmetics Base of Glory Foundation",
                        "brand": "Sugar Cosmetics",
                        "price": 1299,
                        "skin_tones": ["fair", "medium", "olive", "dark"],
                        "undertones": ["warm", "cool", "neutral"],
                        "coverage": "full",
                        "finish": "radiant matte",
                        "key_features": ["buildable", "long-wearing", "transfer-resistant"],
                        "where_to_buy": ["Nykaa", "Sugar stores", "Amazon"],
                        "best_for": ["special occasions", "photography", "long events"],
                        "category": "foundation"
                    }
                ],
                "lipstick": [
                    {
                        "id": "l1",
                        "product_name": "Sugar Cosmetics Matte As Hell Lipstick",
                        "brand": "Sugar Cosmetics",
                        "price": 799,
                        "shades": ["reds", "pinks", "nudes", "berries"],
                        "finish": "matte",
                        "skin_tones": ["all"],
                        "undertones": ["warm", "cool"],
                        "key_features": ["highly pigmented", "transfer-proof", "long-lasting"],
                        "where_to_buy": ["Nykaa", "Sugar stores", "Amazon"],
                        "best_for": ["bold looks", "special events", "statement lips"],
                        "category": "lipstick"
                    },
                    {
                        "id": "l2",
                        "product_name": "Lakme Enrich Matte Lipstick",
                        "brand": "Lakme",
                        "price": 450,
                        "shades": ["classic reds", "rosy pinks", "brown nudes"],
                        "finish": "matte",
                        "skin_tones": ["fair", "medium", "olive"],
                        "undertones": ["warm", "neutral"],
                        "key_features": ["moisturizing", "comfortable wear", "Indian skin tested"],
                        "where_to_buy": ["Nykaa", "Amazon", "Lakme counters"],
                        "best_for": ["daily wear", "office looks", "budget-friendly"],
                        "category": "lipstick"
                    }
                ],
                "eyeshadow": [
                    {
                        "id": "e1",
                        "product_name": "Sugar Cosmetics Blend The Rules Eyeshadow Palette",
                        "brand": "Sugar Cosmetics",
                        "price": 1599,
                        "shades": ["neutral browns", "warm golds", "deep berries"],
                        "finish": ["matte", "shimmer", "metallic"],
                        "skin_tones": ["all"],
                        "undertones": ["warm"],
                        "key_features": ["highly pigmented", "blendable", "long-lasting"],
                        "where_to_buy": ["Nykaa", "Sugar stores", "Amazon"],
                        "best_for": ["versatile looks", "day to night", "travel"],
                        "category": "eyeshadow"
                    }
                ],
                "skincare": [
                    {
                        "id": "s1",
                        "product_name": "Himalaya Purifying Neem Face Wash",
                        "brand": "Himalaya",
                        "price": 140,
                        "skin_types": ["oily", "combination", "acne-prone"],
                        "key_ingredients": ["neem", "turmeric"],
                        "key_features": ["antibacterial", "oil control", "natural"],
                        "where_to_buy": ["pharmacies", "Amazon", "grocery stores"],
                        "best_for": ["Indian climate", "monsoon", "daily cleansing"],
                        "category": "skincare"
                    },
                    {
                        "id": "s2",
                        "product_name": "Plum Green Tea Day-Light Sunscreen",
                        "brand": "Plum",
                        "price": 445,
                        "skin_types": ["all"],
                        "spf": 35,
                        "key_features": ["broad spectrum", "lightweight", "non-greasy"],
                        "where_to_buy": ["Nykaa", "Amazon", "Plum website"],
                        "best_for": ["daily protection", "Indian sun", "under makeup"],
                        "category": "skincare"
                    }
                ]
            }
            
            # Save default file
            with open(beauty_products_file, 'w', encoding='utf-8') as f:
                json.dump(default_beauty_products, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Created default beauty products file at {beauty_products_file}")
        
        # Load beauty products from JSON file
        try:
            with open(beauty_products_file, 'r', encoding='utf-8') as f:
                beauty_products_db = json.load(f)
            
            logger.info(f"Loaded beauty products from {beauty_products_file}")
            
        except Exception as e:
            logger.error(f"Failed to load beauty products from JSON: {e}")
            return {
                "error": True,
                "message": f"Failed to load beauty products database: {str(e)}"
            }
        
        # Apply filters
        filtered_products = []
        
        for product_category, products in beauty_products_db.items():
            # Apply category filter
            if category and category.lower() != product_category.lower():
                continue
                
            for product in products:
                # Apply price filter
                if max_price and product.get("price", 0) > max_price:
                    continue
                    
                # Apply skin tone filter
                if skin_tone and "skin_tones" in product:
                    if skin_tone.lower() not in [tone.lower() for tone in product["skin_tones"]]:
                        continue
                
                # Apply brand filter
                if brand and product.get("brand", "").lower() != brand.lower():
                    continue
                
                # Ensure category is set in product
                if "category" not in product:
                    product["category"] = product_category
                
                filtered_products.append(product)
        
        logger.info(f"Found {len(filtered_products)} beauty products after filtering")
        
        return {
            "success": True,
            "count": len(filtered_products),
            "products": filtered_products,
            "message": f"Found {len(filtered_products)} beauty products",
            "filters_applied": {
                "category": category,
                "max_price": max_price,
                "skin_tone": skin_tone,
                "brand": brand
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching beauty products: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to fetch beauty products: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def get_beauty_product_recommendations(
    phone_number: str,
    category: Optional[str] = None,
    budget_max: Optional[float] = None,
    skin_tone: Optional[str] = None,
    preferences: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Get beauty product data and context for personalized recommendations.
    The actual recommendation logic will be handled by the main LLM.
    
    Args:
        phone_number: User's phone number
        category: Specific product category (foundation, lipstick, eyeshadow, etc.)
        budget_max: Maximum budget in INR
        skin_tone: User's skin tone (fair, medium, dark)
        preferences: Additional preferences (brand, finish, etc.)
    
    Returns:
        Dictionary containing product database and user context for LLM recommendations
    """
    logger.info(f"Getting beauty product recommendations for {phone_number}")
    
    try:
        # Get user's face analysis from session if available
        import redis
        redis_config = {
            'host': os.getenv('REDIS_HOST', 'localhost'),
            'port': int(os.getenv('REDIS_PORT', 6379)),
            'db': int(os.getenv('REDIS_DB', 0))
        }
        
        redis_client = redis.Redis(
            host=redis_config['host'],
            port=redis_config['port'],
            db=redis_config['db'],
            decode_responses=True
        )
        
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        face_analysis = None
        beauty_history = []
        
        if session_data_str:
            session_data = json.loads(session_data_str)
            face_analysis = session_data.get("face_analysis", {}).get("analysis")
            beauty_history = session_data.get("beauty_consultations", [])
        
        # Get beauty products using the dedicated tool
        # Call get_beauty_products to fetch products from JSON
        beauty_products_result = await get_beauty_products(
            category=category,
            max_price=budget_max,
            skin_tone=skin_tone,
            brand=preferences.get('brand') if preferences else None
        )
        
        if not beauty_products_result.get("success"):
            return {
                "error": True,
                "message": f"Failed to fetch beauty products: {beauty_products_result.get('message', 'Unknown error')}"
            }
        
        beauty_products = beauty_products_result.get("products", [])
        
        # Group products by category for better organization
        products_by_category = {}
        for product in beauty_products:
            product_category = product.get("category", "other")
            if product_category not in products_by_category:
                products_by_category[product_category] = []
            products_by_category[product_category].append(product)
        
        # User context for recommendations
        user_context = {
            "phone_number": phone_number,
            "requested_category": category,
            "budget_max": budget_max,
            "specified_skin_tone": skin_tone,
            "preferences": preferences or {},
            "has_face_analysis": bool(face_analysis),
            "face_analysis_data": face_analysis,
            "beauty_consultation_history": beauty_history[-3:] if beauty_history else [],
            "indian_market_focus": True
        }
        
        # Recommendation guidelines for LLM
        recommendation_guidelines = {
            "prioritize": ["Indian brands", "climate suitability", "price-performance ratio"],
            "consider": ["skin tone compatibility", "undertone matching", "lifestyle needs"],
            "indian_specific": {
                "climate_factors": ["humidity", "heat", "monsoon", "pollution"],
                "preferred_brands": ["Lakme", "Sugar Cosmetics", "Nykaa", "Maybelline India"],
                "budget_categories": {
                    "budget": "under ₹500",
                    "mid_range": "₹500-₹1500", 
                    "premium": "above ₹1500"
                }
            },
            "selection_criteria": [
                "Match products to user's skin tone and undertone from face analysis",
                "Consider user's budget constraints",
                "Recommend products suitable for Indian climate",
                "Prioritize products with good reviews and availability"
            ]
        }
        
        return {
            "success": True,
            "products_database": products_by_category,
            "total_products": len(beauty_products),
            "user_context": user_context,
            "recommendation_guidelines": recommendation_guidelines,
            "requires_llm_processing": True,
            "message": f"Found {len(beauty_products)} products for LLM recommendation processing",
            "product_source": "JSON database"
        }
        
    except Exception as e:
        logger.error(f"Error getting beauty product recommendations: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to get beauty product recommendations: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def store_face_analysis_result(
    phone_number: str,
    analysis_result: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Store face analysis results in session after LLM processing.
    
    Args:
        phone_number: User's phone number
        analysis_result: Face analysis results from LLM vision processing
    
    Returns:
        Dictionary containing storage status
    """
    logger.info(f"Storing face analysis result for {phone_number}")
    
    try:
        import redis
        redis_config = {
            'host': os.getenv('REDIS_HOST', 'localhost'),
            'port': int(os.getenv('REDIS_PORT', 6379)),
            'db': int(os.getenv('REDIS_DB', 0))
        }
        
        redis_client = redis.Redis(
            host=redis_config['host'],
            port=redis_config['port'],
            db=redis_config['db'],
            decode_responses=True
        )
        
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        if session_data_str:
            session_data = json.loads(session_data_str)
        else:
            session_data = {"phone_number": phone_number}
        
        # Store complete face analysis
        session_data["face_analysis"] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "analysis": analysis_result,
            "status": "completed",
            "confidence_score": analysis_result.get("confidence_score", 0.8)
        }
        
        # Clear the pending analysis request
        if "face_analysis_request" in session_data:
            session_data["face_analysis_request"]["status"] = "completed"
        
        session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
        redis_client.setex(
            session_key,
            session_ttl,
            json.dumps(session_data)
        )
        
        logger.info(f"Face analysis result stored successfully for {phone_number}")
        
        return {
            "success": True,
            "phone_number": phone_number,
            "stored_analysis": True,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "Face analysis result stored successfully in session"
        }
        
    except Exception as e:
        logger.error(f"Error storing face analysis result: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to store face analysis result: {str(e)}"
        }

# === MAIN ENTRY POINT ===

if __name__ == "__main__":
    logger.info("="*60)
    logger.info("ENHANCED CLOTHING & BEAUTY MCP SERVER")
    logger.info(f"Process ID: {os.getpid()}")
    logger.info(f"Parent Process ID: {os.getppid()}")
    logger.info(f"Python executable: {sys.executable}")
    logger.info(f"Working directory: {os.getcwd()}")
    logger.info("="*60)
    
    try:
        # Run the server with stdio transport
        logger.info("Starting Enhanced MCP server with stdio transport")
        mcp.run(transport="stdio")
    except KeyboardInterrupt:
        logger.info("Server interrupted by user")
    except Exception as e:
        logger.critical(f"Server crashed: {str(e)}", exc_info=True)
        sys.exit(1)
    
    logger.info("Server shutdown complete")