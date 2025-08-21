#!/usr/bin/env python3
"""
Minimal test server to debug startup issues
"""

import os
import sys
import logging

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('test_server_minimal.log', mode='a')
    ]
)

logger = logging.getLogger(__name__)

logger.info("="*60)
logger.info("MINIMAL TEST SERVER STARTING")
logger.info("="*60)

try:
    logger.info("Testing MCP import...")
    from mcp.server.fastmcp import FastMCP
    logger.info("✓ MCP import successful")
    
    logger.info("Creating FastMCP instance...")
    mcp = FastMCP("test-server", version="1.0.0")
    logger.info("✓ FastMCP instance created")
    
    @mcp.tool()
    async def test_tool(message: str) -> dict:
        """Test tool"""
        return {"message": f"Echo: {message}"}
    
    logger.info("✓ Tool registered")
    
    logger.info("Starting server...")
    mcp.run(transport="stdio")
    
except Exception as e:
    logger.error(f"Server failed: {e}", exc_info=True)
    sys.exit(1)