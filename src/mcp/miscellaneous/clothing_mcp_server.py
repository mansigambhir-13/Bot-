#!/usr/bin/env python3
"""
Clothing Try-On MCP Server
Provides tools for clothing catalog, virtual try-on, and order management
"""

import os
import sys
import json
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# MCP SDK imports
from mcp.server import Server
from mcp.types import Tool, TextContent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('clothing_mcp_server.log', mode='a')
    ]
)
logger = logging.getLogger(__name__)

# Try importing dependencies, but don't fail if not available
try:
    import redis.asyncio as redis
    from motor.motor_asyncio import AsyncIOMotorClient
    from src.models import Clothes, User, TryOnSession, Order, init_db
    from src.services.tryon_service import TryOnService
    from src.services.image_service import ImageService
    FULL_FEATURES = True
except ImportError as e:
    logger.warning(f"Some imports failed: {e}. Running with limited features.")
    FULL_FEATURES = False


class Dependencies:
    """Global dependencies container"""
    def __init__(self):
        self.mongo_client: Optional[AsyncIOMotorClient] = None
        self.redis_client: Optional[redis.Redis] = None
        self.tryon_service: Optional[TryOnService] = None
        self.image_service: Optional[ImageService] = None


deps = Dependencies()


async def initialize_dependencies():
    """Initialize server dependencies"""
    global deps
    
    if not FULL_FEATURES:
        logger.warning("Running with limited features - dependencies not available")
        return
    
    try:
        # Initialize MongoDB
        mongo_uri = os.getenv("MONGODB_URI")
        if not mongo_uri:
            raise ValueError("MONGODB_URI environment variable is required")
        db_name = os.getenv("DB_NAME", "clothing_bot")
        deps.mongo_client = await init_db(mongo_uri, db_name)
        logger.info(f"MongoDB connected to {db_name}")
        
        # Initialize Redis
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        deps.redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}")
        logger.info(f"Redis connected to {redis_host}:{redis_port}")
        
        # Initialize services
        deps.tryon_service = TryOnService()
        deps.image_service = ImageService()
        logger.info("Services initialized")
        
    except Exception as e:
        logger.error(f"Failed to initialize dependencies: {e}")
        raise


async def cleanup_dependencies():
    """Cleanup server dependencies"""
    global deps
    
    try:
        if deps.redis_client:
            await deps.redis_client.close()
            logger.info("Redis connection closed")
        if deps.mongo_client:
            deps.mongo_client.close()
            logger.info("MongoDB connection closed")
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")


# Tool handler functions
async def handle_browse_catalog(arguments: Dict[str, Any]) -> List[TextContent]:
    """Browse clothing catalog with filters"""
    try:
        if not FULL_FEATURES:
            # Return mock data if dependencies not available
            return [TextContent(
                type="text",
                text=json.dumps({
                    "success": True,
                    "count": 2,
                    "items": [
                        {
                            "id": "1",
                            "name": "Classic White Shirt",
                            "category": "shirt",
                            "price": 29.99,
                            "sizes": ["S", "M", "L", "XL"],
                            "colors": ["white", "blue"],
                            "tryon_ready": True
                        },
                        {
                            "id": "2",
                            "name": "Summer Dress",
                            "category": "dress",
                            "price": 49.99,
                            "sizes": ["XS", "S", "M", "L"],
                            "colors": ["red", "floral"],
                            "tryon_ready": True
                        }
                    ]
                })
            )]
        
        # Build query
        query = {}
        category = arguments.get("category")
        subcategory = arguments.get("subcategory")
        size = arguments.get("size")
        color = arguments.get("color")
        min_price = arguments.get("min_price")
        max_price = arguments.get("max_price")
        limit = arguments.get("limit", 10)
        
        if category:
            query["category"] = category
        if subcategory:
            query["subcategory"] = subcategory
        if size:
            query["available_sizes"] = {"$in": [size]}
        if color:
            query["colors"] = {"$in": [color]}
        if min_price or max_price:
            price_query = {}
            if min_price:
                price_query["$gte"] = min_price
            if max_price:
                price_query["$lte"] = max_price
            query["price"] = price_query
        
        # Execute query
        clothes = await Clothes.find(query).limit(limit).to_list()
        
        # Format results
        items = []
        for item in clothes:
            items.append({
                "id": str(item.id),
                "sku": item.sku,
                "name": item.name,
                "category": item.category,
                "price": item.price,
                "sizes": item.available_sizes,
                "colors": item.colors,
                "image": item.main_image_url,
                "tryon_ready": item.tryon_ready
            })
        
        result = {
            "success": True,
            "count": len(items),
            "items": items
        }
        
        return [TextContent(type="text", text=json.dumps(result))]
        
    except Exception as e:
        logger.error(f"Error browsing catalog: {e}")
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": f"Failed to browse catalog: {str(e)}"
            })
        )]


async def handle_update_session(arguments: Dict[str, Any]) -> List[TextContent]:
    """Update session data"""
    try:
        phone_number = arguments.get("phone_number")
        updates = arguments.get("updates", {})
        
        if not phone_number:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "success": False,
                    "error": "Phone number is required"
                })
            )]
        
        if not FULL_FEATURES or not deps.redis_client:
            # Return success without actually updating
            return [TextContent(
                type="text",
                text=json.dumps({
                    "success": True,
                    "message": "Session updated (mock)"
                })
            )]
        
        # Get current session
        session_key = f"session:{phone_number}"
        current_session = await deps.redis_client.get(session_key)
        
        if current_session:
            session_data = json.loads(current_session)
        else:
            session_data = {"phone_number": phone_number}
        
        # Deep merge updates
        for key, value in updates.items():
            if isinstance(value, dict) and key in session_data and isinstance(session_data[key], dict):
                session_data[key].update(value)
            else:
                session_data[key] = value
        
        # Save updated session
        await deps.redis_client.setex(
            session_key,
            86400,  # 24 hours TTL
            json.dumps(session_data)
        )
        
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": True,
                "message": "Session updated successfully"
            })
        )]
        
    except Exception as e:
        logger.error(f"Error updating session: {e}")
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": f"Failed to update session: {str(e)}"
            })
        )]


async def handle_get_item_details(arguments: Dict[str, Any]) -> List[TextContent]:
    """Get detailed information about a specific clothing item"""
    try:
        item_id = arguments.get("item_id")
        
        if not item_id:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "success": False,
                    "error": "Item ID is required"
                })
            )]
        
        if not FULL_FEATURES:
            # Return mock data
            return [TextContent(
                type="text",
                text=json.dumps({
                    "success": True,
                    "item": {
                        "id": item_id,
                        "name": "Classic White Shirt",
                        "category": "shirt",
                        "price": 29.99,
                        "sizes": ["S", "M", "L", "XL"],
                        "colors": ["white", "blue"],
                        "description": "A classic white shirt perfect for any occasion",
                        "material": "100% Cotton",
                        "tryon_ready": True
                    }
                })
            )]
        
        # Real implementation would query database here
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": "Database query not implemented"
            })
        )]
        
    except Exception as e:
        logger.error(f"Error getting item details: {e}")
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": f"Failed to get item details: {str(e)}"
            })
        )]


# Main server function
async def main():
    """Run the MCP server"""
    logger.info("="*60)
    logger.info("CLOTHING TRY-ON MCP SERVER STARTING")
    logger.info(f"Python version: {sys.version}")
    logger.info(f"Working directory: {os.getcwd()}")
    logger.info("="*60)
    
    # Create server instance
    server = Server("clothing-tryon-mcp")
    
    # Register tools
    @server.list_tools()
    async def list_tools() -> List[Tool]:
        """List available tools"""
        return [
            Tool(
                name="browse_catalog",
                description="Browse clothing catalog with optional filters",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "description": "Clothing category (shirt, dress, pants, etc.)"},
                        "subcategory": {"type": "string", "description": "Subcategory of clothing"},
                        "size": {"type": "string", "description": "Size filter (S, M, L, XL, etc.)"},
                        "color": {"type": "string", "description": "Color filter"},
                        "min_price": {"type": "number", "description": "Minimum price"},
                        "max_price": {"type": "number", "description": "Maximum price"},
                        "limit": {"type": "integer", "description": "Number of items to return", "default": 10}
                    }
                }
            ),
            Tool(
                name="get_item_details",
                description="Get detailed information about a specific clothing item",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "item_id": {"type": "string", "description": "The ID of the clothing item"}
                    },
                    "required": ["item_id"]
                }
            ),
            Tool(
                name="update_session",
                description="Update session data for the user",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "phone_number": {"type": "string", "description": "User's phone number"},
                        "updates": {"type": "object", "description": "Data to update in session"}
                    },
                    "required": ["phone_number", "updates"]
                }
            )
        ]
    
    @server.call_tool()
    async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle tool calls"""
        logger.info(f"Tool called: {name} with arguments: {arguments}")
        
        if name == "browse_catalog":
            return await handle_browse_catalog(arguments)
        elif name == "get_item_details":
            return await handle_get_item_details(arguments)
        elif name == "update_session":
            return await handle_update_session(arguments)
        else:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "error": f"Unknown tool: {name}"
                })
            )]
    
    try:
        # Initialize dependencies
        await initialize_dependencies()
        
        # Run the server
        from mcp.server.stdio import stdio_server
        from mcp.server import InitializationOptions
        from mcp.types import ServerCapabilities
        
        async with stdio_server() as (read_stream, write_stream):
            logger.info("Server started successfully")
            # Provide initialization options
            init_options = InitializationOptions(
                server_name="clothing-tryon-mcp",
                server_version="1.0.0",
                capabilities=ServerCapabilities(
                    tools={"listChanged": True},
                    prompts={"listChanged": True}
                )
            )
            await server.run(read_stream, write_stream, init_options)
            
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        raise
    finally:
        await cleanup_dependencies()
        logger.info("Server shutdown complete")


if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Run the server
    asyncio.run(main())