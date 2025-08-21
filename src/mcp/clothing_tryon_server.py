#!/usr/bin/env python3
"""
Enhanced Clothing Try-On & Beauty Consultation MCP Server
Provides tools for virtual try-on, beauty consultation, session management, and order processing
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
from datetime import datetime, timezone, timedelta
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
    "enhanced-clothing-beauty-mcp"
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
    logger.info("CLOTHING TRY-ON MCP SERVER STARTING")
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

# === TOOL DEFINITIONS ===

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
async def update_session(
    phone_number: str,
    updates: Dict[str, Any],
    service_name: Optional[str] = None,
    update_mode: str = "merge"
) -> Dict[str, Any]:
    """
    Update user session data in Redis with support for the new comprehensive schema.
    
    Args:
        phone_number: User's phone number
        updates: Dictionary of session data to update
        service_name: Optional service name (e.g., "fashion", "beauty") for service-specific updates
        update_mode: "merge" (deep merge) or "replace" (replace entire keys)
    
    Returns:
        Dictionary containing update status
    """
    logger.info(f"Updating session for {phone_number} with {len(updates)} fields, service: {service_name}, mode: {update_mode}")
    
    def deep_merge(base: Dict[str, Any], updates: Dict[str, Any]) -> None:
        """Recursively merge updates into base dictionary"""
        for key, value in updates.items():
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                deep_merge(base[key], value)
            else:
                base[key] = value
    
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
            # Create new session with comprehensive schema
            logger.info(f"Creating new session for {phone_number}")
            current_time = datetime.now(timezone.utc).isoformat()
            session_data = {
                "user_data": {
                    "user_info": {
                        "phone_number": phone_number,
                        "name": "Yathrath",  # Default
                        "email": "",
                        "location": "Delhi",  # Default
                        "created_at": current_time,
                        "last_updated": current_time
                    },
                    "user_physical_profile": {},
                    "user_purchase_pattern": {},
                    "user_behavioural_pattern": {},
                    "user_life_events": {},
                    "user_product_feedback": {},
                    "user_active_services": ["fashion"]  # Default
                },
                "fashion": {
                    "product_list": [],
                    "selected_product_data": {},
                    "service_state": "initial",
                    "browsing_history": [],
                    "try_on_data": {},
                    "cart_items": [],
                    # Legacy compatibility
                    "browsing_state": {},
                    "tryon_state": {},
                    "order_state": {}
                },
                "beauty": {
                    "product_list": [],
                    "selected_product_data": {},
                    "service_state": "initial",
                    "consultation_data": {},
                    "face_analysis": {},
                    "recommendations": []
                },
                "service_support": {
                    "issue": {},
                    "product": {},
                    "support_status": "none"
                },
                "conversation_data": {
                    "history": [],
                    "context_summary": "",
                    "last_interaction": current_time,
                    "message_count": 0
                },
                # Legacy compatibility fields
                "phone_number": phone_number,
                "conversation_flow_state": "initial",
                "user_details": {
                    "name": "Yathrath",
                    "id": None,
                    "address": "Delhi"
                },
                "conversation_history": [],
                "created_at": current_time,
                "last_updated": current_time
            }
        
        # Apply updates based on service_name
        if service_name and service_name in ["fashion", "beauty", "service_support"]:
            # Service-specific update
            if service_name not in session_data:
                session_data[service_name] = {}
            
            if update_mode == "merge":
                deep_merge(session_data[service_name], updates)
            else:
                session_data[service_name] = updates
            
            # Also update service state if present
            if "service_state" in updates:
                session_data[service_name]["service_state"] = updates["service_state"]
            
            # Add service to active services if not present
            if "user_data" in session_data and service_name != "service_support":
                active_services = session_data["user_data"].get("user_active_services", [])
                if service_name not in active_services:
                    active_services.append(service_name)
                    session_data["user_data"]["user_active_services"] = active_services
        else:
            # General session update
            if update_mode == "merge":
                deep_merge(session_data, updates)
            else:
                for key, value in updates.items():
                    session_data[key] = value
        
        # Update timestamps
        current_time = datetime.now(timezone.utc).isoformat()
        session_data["last_updated"] = current_time
        
        if "user_data" in session_data:
            session_data["user_data"]["user_info"]["last_updated"] = current_time
        
        if "conversation_data" in session_data:
            session_data["conversation_data"]["last_interaction"] = current_time
        
        # Save back to Redis with TTL
        session_ttl = int(os.getenv('SESSION_EXPIRY', 86400))  # 24 hours default
        redis_client.setex(
            session_key,
            session_ttl,
            json.dumps(session_data)
        )
        
        logger.info(f"Successfully updated session for {phone_number}")
        
        return {
            "success": True,
            "phone_number": phone_number,
            "service_name": service_name,
            "update_mode": update_mode,
            "message": f"Successfully updated session{' for ' + service_name if service_name else ''}",
            "timestamp": current_time
        }
        
    except Exception as e:
        logger.error(f"Error updating session: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Session update failed: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def get_cloth_product(
    category: Optional[str] = None,
    max_price: Optional[float] = None,
    include_images: bool = True,
    limit: int = 50
) -> Dict[str, Any]:
    """
    Fetch clothes from Supabase PostgreSQL with optional filters.
    
    Args:
        category: Optional category filter (e.g., "tshirt", "shirt", "dress")
        max_price: Optional maximum price filter
        include_images: Whether to include image URLs (default: True)
        limit: Maximum number of products to return (default: 50)
    
    Returns:
        Dictionary containing list of clothes with their details and images
    """
    logger.info(f"Fetching clothes from Supabase - category: {category}, max_price: {max_price}, limit: {limit}")
    
    try:
        import asyncpg
        from dotenv import load_dotenv
        load_dotenv()
        
        # Get Supabase database URL from environment
        db_url = os.getenv("DEMO_DATABASE_URL")
        if not db_url:
            logger.error("DEMO_DATABASE_URL environment variable is required")
            return {
                "error": True,
                "message": "Supabase database connection URL not available"
            }
        
        # Create database connection
        logger.info("Connecting to Supabase PostgreSQL...")
        connection = await asyncpg.connect(db_url)
        
        try:
            # Build query with filters
            query = "SELECT * FROM public.products WHERE stock_qty > 0"  # Only show items in stock
            params = []
            param_count = 0
            
            if category:
                param_count += 1
                query += f" AND category ILIKE ${param_count}"
                params.append(f"%{category}%")
                logger.info(f"Added category filter: {category}")
            
            if max_price:
                param_count += 1
                query += f" AND price <= ${param_count}"
                params.append(max_price)
                logger.info(f"Added price filter: <= {max_price}")
            
            # Add ordering and limit
            query += " ORDER BY id DESC"
            if limit:
                param_count += 1
                query += f" LIMIT ${param_count}"
                params.append(limit)
            
            logger.info(f"Executing query: {query}")
            logger.info(f"With parameters: {params}")
            
            # Execute query
            rows = await connection.fetch(query, *params)
            
            logger.info(f"Raw query returned {len(rows)} rows")
            
            # Convert to list of dictionaries with proper field mapping
            clothes_list = []
            for row in rows:
                product = {
                    "id": row["id"],
                    "sku": row["sku_number"],  # Map sku_number to sku for compatibility
                    "sku_number": row["sku_number"],
                    "name": row["product_name"],  # Map product_name to name for compatibility
                    "product_name": row["product_name"],
                    "category": row["category"],
                    "size": row["size"],
                    "color": row["color"],
                    "price": float(row["price"]),  # Ensure price is float
                    "stock_qty": row["stock_qty"],
                    "product_image": row["product_image"],
                    # Add compatibility fields for existing code
                    "main_image_url": row["product_image"]  # Map product_image to main_image_url
                }
                
                # Handle image URL processing
                if include_images and product["product_image"]:
                    image_url = product["product_image"]
                    
                    # Log the image URL for debugging
                    logger.info(f"Item SKU {product['sku']} has image URL: {image_url}")
                    
                    # Ensure the URL is valid
                    if image_url and not image_url.startswith("http"):
                        logger.warning(f"Item SKU {product['sku']} has non-HTTP URL: {image_url}")
                
                clothes_list.append(product)
            
            logger.info(f"Processed {len(clothes_list)} clothing items from Supabase")
            
            return {
                "success": True,
                "count": len(clothes_list),
                "clothes": clothes_list,
                "message": f"Found {len(clothes_list)} items from Supabase",
                "database": "supabase_postgresql",
                "table": "public.products"
            }
            
        finally:
            await connection.close()
            logger.info("Closed Supabase connection")
            
    except Exception as e:
        logger.error(f"Error fetching clothes from Supabase: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to fetch clothes from Supabase: {str(e)}",
            "database": "supabase_postgresql"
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
        items: List of items to order, each containing:
            - sku: Product SKU
            - name: Product name
            - quantity: Quantity to order
            - size: Selected size
            - color: Selected color
            - price: Unit price
        delivery_address: Delivery address (hardcoded for now)
        contact_info: Contact information containing name, phone, email (hardcoded for now)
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
                    
                    # Create follow-up event for order review
                    try:
                        from src.services.followup_service import FollowUpService
                        
                        followup_service = FollowUpService()
                        await followup_service.connect()
                        
                        # Create order event
                        await followup_service.create_order_event(
                            user_phone=phone_number,
                            order_data={
                                "order_id": order_id,
                                "items": items,
                                "total_amount": total_amount if 'total_amount' in locals() else 0,
                                "expected_delivery": (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
                            }
                        )
                        
                        # Cancel cart events since order was placed
                        await followup_service.cancel_user_cart_events(
                            user_phone=phone_number,
                            reason="user_purchased"
                        )
                        
                        await followup_service.disconnect()
                        logger.info(f"Created order follow-up event for {phone_number}")
                        
                    except Exception as e:
                        logger.error(f"Failed to create order follow-up event: {e}")
                        # Don't fail the order if follow-up fails
                    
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
async def add_to_cart(
    phone_number: str,
    product: Dict[str, Any],
    quantity: int = 1
) -> Dict[str, Any]:
    """
    Add a product to user's cart and create follow-up event for cart abandonment.
    
    Args:
        phone_number: User's phone number
        product: Product details containing SKU, name, price, size, color, etc.
        quantity: Quantity to add (default: 1)
    
    Returns:
        Dictionary containing cart status and item details
    """
    logger.info(f"Adding product {product.get('sku')} to cart for {phone_number}")
    
    try:
        # Get Redis client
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
        
        # Get session data
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        if session_data_str:
            session_data = json.loads(session_data_str)
        else:
            session_data = {
                "user_data": {
                    "phone_number": phone_number,
                    "cart_items": []
                }
            }
        
        # Get or initialize cart
        cart_items = session_data.get("user_data", {}).get("cart_items", [])
        
        # Create cart item
        cart_item_id = str(uuid.uuid4())
        cart_item = {
            "cart_item_id": cart_item_id,
            "sku": product.get("sku"),
            "name": product.get("name"),
            "price": product.get("price", 0),
            "size": product.get("size"),
            "color": product.get("color"),
            "quantity": quantity,
            "image_url": product.get("image_url", product.get("main_image_url")),
            "category": product.get("category"),
            "added_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Check if item already exists
        existing_item = None
        for item in cart_items:
            if (item.get("sku") == product.get("sku") and 
                item.get("size") == product.get("size") and 
                item.get("color") == product.get("color")):
                existing_item = item
                break
        
        if existing_item:
            # Update quantity
            existing_item["quantity"] += quantity
            cart_item_id = existing_item["cart_item_id"]
        else:
            # Add new item
            cart_items.append(cart_item)
        
        # Update session
        if "user_data" not in session_data:
            session_data["user_data"] = {}
        session_data["user_data"]["cart_items"] = cart_items
        
        # Calculate cart total
        cart_total = sum(item.get("price", 0) * item.get("quantity", 1) for item in cart_items)
        cart_item_count = len(cart_items)
        
        # Save session
        session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
        redis_client.setex(
            session_key,
            session_ttl,
            json.dumps(session_data)
        )
        
        # Create follow-up event for cart abandonment
        try:
            from src.services.followup_service import FollowUpService
            
            followup_service = FollowUpService()
            await followup_service.connect()
            
            # Create cart event
            await followup_service.create_cart_event(
                user_phone=phone_number,
                product=product,
                cart_data={
                    "cart_item_id": cart_item_id,
                    "quantity": quantity,
                    "total_value": cart_total,
                    "total_items": cart_item_count
                }
            )
            
            await followup_service.disconnect()
            logger.info(f"Created cart follow-up event for {phone_number}")
            
        except Exception as e:
            logger.error(f"Failed to create cart follow-up event: {e}")
            # Don't fail the cart operation if follow-up fails
        
        return {
            "success": True,
            "cart_item_id": cart_item_id,
            "message": f"Added {product.get('name')} to cart",
            "cart_total": cart_total,
            "cart_item_count": cart_item_count,
            "cart_items": cart_items
        }
        
    except Exception as e:
        logger.error(f"Error adding to cart: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to add item to cart: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def get_cart(
    phone_number: str
) -> Dict[str, Any]:
    """
    Get user's current cart contents.
    
    Args:
        phone_number: User's phone number
    
    Returns:
        Dictionary containing cart items and total
    """
    logger.info(f"Getting cart for {phone_number}")
    
    try:
        # Get Redis client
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
        
        # Get session data
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        if not session_data_str:
            return {
                "success": True,
                "cart_items": [],
                "cart_total": 0,
                "cart_item_count": 0,
                "message": "Cart is empty"
            }
        
        session_data = json.loads(session_data_str)
        cart_items = session_data.get("user_data", {}).get("cart_items", [])
        
        # Calculate total
        cart_total = sum(item.get("price", 0) * item.get("quantity", 1) for item in cart_items)
        
        return {
            "success": True,
            "cart_items": cart_items,
            "cart_total": cart_total,
            "cart_item_count": len(cart_items),
            "message": f"Cart contains {len(cart_items)} items"
        }
        
    except Exception as e:
        logger.error(f"Error getting cart: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to get cart: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def clear_cart(
    phone_number: str
) -> Dict[str, Any]:
    """
    Clear all items from user's cart.
    
    Args:
        phone_number: User's phone number
    
    Returns:
        Dictionary containing clear status
    """
    logger.info(f"Clearing cart for {phone_number}")
    
    try:
        # Get Redis client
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
        
        # Get session data
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        if session_data_str:
            session_data = json.loads(session_data_str)
            if "user_data" in session_data:
                session_data["user_data"]["cart_items"] = []
                
                # Save session
                session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
                redis_client.setex(
                    session_key,
                    session_ttl,
                    json.dumps(session_data)
                )
        
        # Cancel cart follow-up events
        try:
            from src.services.followup_service import FollowUpService
            
            followup_service = FollowUpService()
            await followup_service.connect()
            
            # Cancel all cart events for this user
            cancelled_count = await followup_service.cancel_user_cart_events(
                user_phone=phone_number,
                reason="cart_cleared"
            )
            
            await followup_service.disconnect()
            logger.info(f"Cancelled {cancelled_count} cart follow-up events for {phone_number}")
            
        except Exception as e:
            logger.error(f"Failed to cancel cart follow-up events: {e}")
        
        return {
            "success": True,
            "message": "Cart cleared successfully"
        }
        
    except Exception as e:
        logger.error(f"Error clearing cart: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to clear cart: {str(e)}"
        }

@mcp.tool()
@log_execution_time
async def update_payment_status(
    phone_number: str,
    order_id: str,
    payment_status: str,
    payment_id: Optional[str] = None,
    payment_link_id: Optional[str] = None,
    payment_link_url: Optional[str] = None
) -> Dict[str, Any]:
    """
    Update payment status for an order.
    
    Args:
        phone_number: User's phone number
        order_id: Order ID
        payment_status: New payment status (pending, processing, completed, failed)
        payment_id: Razorpay payment ID
        payment_link_id: Razorpay payment link ID
        payment_link_url: Payment link URL
    
    Returns:
        Dictionary containing update status
    """
    logger.info(f"Updating payment status for order {order_id} to {payment_status}")
    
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
        
        if not session_data_str:
            return {
                "error": True,
                "message": "Session not found"
            }
        
        session_data = json.loads(session_data_str)
        last_order = session_data.get("last_order", {})
        
        if not last_order or last_order.get("order_id") != order_id:
            return {
                "error": True,
                "message": "Order not found in session"
            }
        
        # Update payment information
        last_order["payment_status"] = payment_status
        if payment_id:
            last_order["payment_id"] = payment_id
        if payment_link_id:
            last_order["payment_link_id"] = payment_link_id
        if payment_link_url:
            last_order["payment_link_url"] = payment_link_url
        
        last_order["payment_updated_at"] = datetime.now(timezone.utc).isoformat()
        
        # Save updated session
        session_data["last_order"] = last_order
        session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
        redis_client.setex(
            session_key,
            session_ttl,
            json.dumps(session_data)
        )
        
        logger.info(f"Payment status updated for order {order_id}")
        
        return {
            "success": True,
            "order_id": order_id,
            "payment_status": payment_status,
            "message": f"Payment status updated to {payment_status}"
        }
        
    except Exception as e:
        logger.error(f"Error updating payment status: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Payment status update failed: {str(e)}"
        }

# ========================================
# BEAUTY CONSULTATION TOOLS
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

# Removed get_beauty_products function - now using get_beauty_product (PostgreSQL version)

# Removed get_beauty_product_recommendations - merged into get_beauty_product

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

@mcp.tool()
@log_execution_time
async def get_beauty_product(
    category: Optional[str] = None,
    brand: Optional[str] = None,
    max_price: Optional[float] = None,
    skin_tone: Optional[str] = None,
    limit: int = 50,
    include_recommendation_context: bool = False,
    phone_number: Optional[str] = None,
    preferences: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Fetch beauty products from PostgreSQL database with optional recommendation context.
    
    Args:
        category: Optional category filter (foundation, lipstick, eyeshadow, skincare, etc.)
        brand: Optional brand filter
        max_price: Optional maximum price filter
        skin_tone: Optional skin tone filter (fair, light, medium, olive, tan, dark)
        limit: Maximum number of products to return (default: 50)
        include_recommendation_context: Whether to include LLM recommendation context
        phone_number: User's phone number (required if include_recommendation_context is True)
        preferences: Additional preferences (used with recommendation context)
    
    Returns:
        Dictionary containing beauty products and optionally recommendation context
    """
    logger.info(f"Fetching beauty products - category: {category}, brand: {brand}, max_price: {max_price}, skin_tone: {skin_tone}, recommendation_context: {include_recommendation_context}")
    
    try:
        import asyncpg
        from dotenv import load_dotenv
        load_dotenv()
        
        # Get database URL from environment
        db_url = os.getenv("DEMO_DATABASE_URL")
        if not db_url:
            return {
                "error": True,
                "message": "DEMO_DATABASE_URL environment variable is required"
            }
        
        # Create database connection
        connection = await asyncpg.connect(db_url)
        
        try:
            # Build query with filters
            query = "SELECT * FROM public.beauty_products WHERE is_active = true"
            params = []
            param_count = 0
            
            if category:
                param_count += 1
                query += f" AND category ILIKE ${param_count}"
                params.append(f"%{category}%")
            
            if brand:
                param_count += 1
                query += f" AND brand ILIKE ${param_count}"
                params.append(f"%{brand}%")
            
            if max_price:
                param_count += 1
                query += f" AND price <= ${param_count}"
                params.append(max_price)
            
            if skin_tone:
                param_count += 1
                query += f" AND ${param_count} = ANY(skin_tones)"
                params.append(skin_tone.lower())
            
            # Apply brand filter from preferences if not already filtered
            if not brand and preferences and preferences.get('brand'):
                param_count += 1
                query += f" AND brand ILIKE ${param_count}"
                params.append(f"%{preferences['brand']}%")
            
            # Add ordering and limit
            query += " ORDER BY created_at DESC"
            if limit:
                param_count += 1
                query += f" LIMIT ${param_count}"
                params.append(limit)
            
            logger.info(f"Executing query: {query}")
            logger.info(f"With parameters: {params}")
            
            # Execute query
            rows = await connection.fetch(query, *params)
            
            # Convert to list of dictionaries
            products = []
            for row in rows:
                product = dict(row)
                # Convert arrays to lists for JSON serialization
                if product.get('skin_tones'):
                    product['skin_tones'] = list(product['skin_tones'])
                if product.get('undertones'):
                    product['undertones'] = list(product['undertones'])
                if product.get('shades'):
                    product['shades'] = list(product['shades'])
                if product.get('skin_types'):
                    product['skin_types'] = list(product['skin_types'])
                if product.get('key_ingredients'):
                    product['key_ingredients'] = list(product['key_ingredients'])
                if product.get('key_features'):
                    product['key_features'] = list(product['key_features'])
                if product.get('best_for'):
                    product['best_for'] = list(product['best_for'])
                if product.get('where_to_buy'):
                    product['where_to_buy'] = list(product['where_to_buy'])
                
                # Convert timestamps to ISO format
                if product.get('created_at'):
                    product['created_at'] = product['created_at'].isoformat()
                if product.get('updated_at'):
                    product['updated_at'] = product['updated_at'].isoformat()
                
                products.append(product)
            
            logger.info(f"Found {len(products)} beauty products")
            
            # If recommendation context is requested, add it
            if include_recommendation_context and phone_number:
                # Get user's face analysis from session if available
                import redis
                face_analysis = None
                beauty_history = []
                
                try:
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
                        face_analysis = session_data.get("face_analysis", {}).get("analysis")
                        beauty_history = session_data.get("beauty_consultations", [])
                except Exception as e:
                    logger.error(f"Failed to get session data: {e}")
                
                # Group products by category
                products_by_category = {}
                for product in products:
                    product_category = product.get("category", "other")
                    if product_category not in products_by_category:
                        products_by_category[product_category] = []
                    products_by_category[product_category].append(product)
                
                # User context for recommendations
                user_context = {
                    "phone_number": phone_number,
                    "requested_category": category,
                    "budget_max": max_price,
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
                    "count": len(products),
                    "products": products,
                    "products_by_category": products_by_category,
                    "user_context": user_context,
                    "recommendation_guidelines": recommendation_guidelines,
                    "requires_llm_processing": True,
                    "message": f"Found {len(products)} beauty products with recommendation context",
                    "filters_applied": {
                        "category": category,
                        "brand": brand,
                        "max_price": max_price,
                        "skin_tone": skin_tone,
                        "limit": limit
                    }
                }
            else:
                # Return simple product list without recommendation context
                return {
                    "success": True,
                    "count": len(products),
                    "products": products,
                    "message": f"Found {len(products)} beauty products",
                    "filters_applied": {
                        "category": category,
                        "brand": brand,
                        "max_price": max_price,
                        "skin_tone": skin_tone,
                        "limit": limit
                    }
                }
            
        finally:
            await connection.close()
            
    except Exception as e:
        logger.error(f"Error fetching beauty products: {str(e)}", exc_info=True)
        return {
            "error": True,
            "message": f"Failed to fetch beauty products: {str(e)}"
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
        logger.info("Starting MCP server with stdio transport")
        mcp.run(transport="stdio")
    except KeyboardInterrupt:
        logger.info("Server interrupted by user")
    except Exception as e:
        logger.critical(f"Server crashed: {str(e)}", exc_info=True)
        sys.exit(1)
    
    logger.info("Server shutdown complete")