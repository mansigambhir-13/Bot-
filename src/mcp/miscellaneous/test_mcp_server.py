#!/usr/bin/env python3
"""
Simple test MCP server to verify connection
"""

import sys
import json
import asyncio
import logging

# Configure logging to see what's happening
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    """Simple stdio echo server for testing"""
    logger.info("Test MCP server starting...")
    
    try:
        # Read from stdin and write to stdout
        while True:
            line = await asyncio.get_event_loop().run_in_executor(None, sys.stdin.readline)
            if not line:
                break
                
            logger.debug(f"Received: {line.strip()}")
            
            try:
                # Try to parse as JSON-RPC
                data = json.loads(line)
                
                # Handle initialize request
                if data.get("method") == "initialize":
                    response = {
                        "jsonrpc": "2.0",
                        "id": data["id"],
                        "result": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {
                                "tools": {}
                            },
                            "serverInfo": {
                                "name": "test-server",
                                "version": "1.0.0"
                            }
                        }
                    }
                    sys.stdout.write(json.dumps(response) + "\n")
                    sys.stdout.flush()
                    logger.info("Sent initialize response")
                    
                # Handle other requests
                else:
                    logger.debug(f"Unknown method: {data.get('method')}")
                    
            except json.JSONDecodeError:
                logger.error(f"Failed to parse JSON: {line}")
                
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)