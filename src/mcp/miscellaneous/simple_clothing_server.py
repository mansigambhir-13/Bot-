#!/usr/bin/env python3
"""
Simple Clothing MCP Server using FastMCP
"""

import os
import sys
import json
import logging
from typing import Dict, Any

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    logger.error("FastMCP not found, trying alternative import")
    from fastmcp import FastMCP

# Create the MCP server
mcp = FastMCP("clothing-tryon-bot")

@mcp.tool()
async def browse_catalog(
    category: str = None,
    size: str = None,
    color: str = None,
    limit: int = 10
) -> Dict[str, Any]:
    """
    Browse clothing catalog with optional filters
    
    Args:
        category: Clothing category (shirt, dress, pants, etc.)
        size: Size filter (S, M, L, XL, etc.)
        color: Color filter
        limit: Number of items to return
    
    Returns:
        Dictionary with catalog items
    """
    logger.info(f"browse_catalog called with: category={category}, size={size}, color={color}, limit={limit}")
    
    # Mock data for testing
    items = [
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
        },
        {
            "id": "3",
            "name": "Denim Jeans",
            "category": "pants",
            "price": 59.99,
            "sizes": ["28", "30", "32", "34"],
            "colors": ["blue", "black"],
            "tryon_ready": True
        }
    ]
    
    # Filter by category if provided
    if category:
        items = [item for item in items if item["category"] == category]
    
    # Filter by color if provided
    if color:
        items = [item for item in items if color in item["colors"]]
    
    # Filter by size if provided
    if size:
        items = [item for item in items if size in item["sizes"]]
    
    # Limit results
    items = items[:limit]
    
    return {
        "success": True,
        "count": len(items),
        "items": items
    }

@mcp.tool()
async def get_item_details(item_id: str) -> Dict[str, Any]:
    """
    Get detailed information about a specific clothing item
    
    Args:
        item_id: The ID of the clothing item
    
    Returns:
        Dictionary with item details
    """
    logger.info(f"get_item_details called with: item_id={item_id}")
    
    # Mock data
    items_db = {
        "1": {
            "id": "1",
            "name": "Classic White Shirt",
            "category": "shirt",
            "price": 29.99,
            "sizes": ["S", "M", "L", "XL"],
            "colors": ["white", "blue"],
            "description": "A classic white shirt perfect for any occasion",
            "material": "100% Cotton",
            "tryon_ready": True
        },
        "2": {
            "id": "2",
            "name": "Summer Dress",
            "category": "dress",
            "price": 49.99,
            "sizes": ["XS", "S", "M", "L"],
            "colors": ["red", "floral"],
            "description": "Light and breezy summer dress",
            "material": "Cotton blend",
            "tryon_ready": True
        }
    }
    
    item = items_db.get(item_id)
    if item:
        return {
            "success": True,
            "item": item
        }
    else:
        return {
            "success": False,
            "error": "Item not found"
        }

@mcp.tool()
async def update_session(phone_number: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update session data for the user
    
    Args:
        phone_number: User's phone number
        updates: Data to update in session
    
    Returns:
        Success message
    """
    logger.info(f"update_session called with: phone_number={phone_number}, updates={updates}")
    
    # In a real implementation, this would update Redis
    # For now, just return success
    return {
        "success": True,
        "message": "Session updated successfully"
    }

if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    logger.info("Starting Clothing Try-On MCP Server with FastMCP")
    mcp.run()