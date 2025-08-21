"""
MCP Server Manager
Manages multiple MCP server connections and routes tool calls to appropriate servers
"""

import os
import sys
import asyncio
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from contextlib import AsyncExitStack
from dataclasses import dataclass
from enum import Enum

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import structlog

logger = structlog.get_logger()


class ServerType(Enum):
    """Enum for different MCP server types"""
    CLOTHING = "clothing"
    RAZORPAY = "razorpay"


@dataclass
class ServerConfig:
    """Configuration for an MCP server"""
    name: str
    type: ServerType
    command: str
    args: List[str]
    env: Optional[Dict[str, str]] = None
    description: str = ""


@dataclass
class ServerConnection:
    """Active connection to an MCP server"""
    config: ServerConfig
    session: ClientSession
    stdio: Any
    write: Any
    available_tools: List[Any]


class MCPServerManager:
    """Manages multiple MCP server connections"""
    
    def __init__(self):
        self.servers: Dict[ServerType, ServerConnection] = {}
        self.exit_stack = AsyncExitStack()
        self.tool_mapping: Dict[str, ServerType] = {}  # Maps tool names to server types
        
    async def initialize(self):
        """Initialize the server manager and connect to all configured servers"""
        try:
            # Define server configurations
            server_configs = self._get_server_configs()
            
            # Connect to each server
            for config in server_configs:
                try:
                    logger.info(f"Connecting to {config.name} server...")
                    connection = await self._connect_to_server(config)
                    if connection:
                        self.servers[config.type] = connection
                        # Map tools to server
                        for tool in connection.available_tools:
                            self.tool_mapping[tool.name] = config.type
                        logger.info(f"Connected to {config.name} with {len(connection.available_tools)} tools")
                except Exception as e:
                    logger.error(f"Failed to connect to {config.name}: {e}")
                    # Continue with other servers even if one fails
                    
            if not self.servers:
                raise RuntimeError("No MCP servers could be connected")
                
            logger.info(f"Server manager initialized with {len(self.servers)} servers")
            logger.info(f"Total tools available: {len(self.tool_mapping)}")
            
        except Exception as e:
            logger.error(f"Server manager initialization failed: {e}")
            await self.cleanup()
            raise
    
    def _get_server_configs(self) -> List[ServerConfig]:
        """Get configurations for all MCP servers"""
        configs = []
        
        # Clothing Try-On Server
        clothing_server_path = os.path.join(
            os.path.dirname(__file__),
            "clothing_tryon_server.py"
        )
        
        if os.path.exists(clothing_server_path):
            configs.append(ServerConfig(
                name="Clothing Try-On",
                type=ServerType.CLOTHING,
                command=sys.executable,
                args=["-u", clothing_server_path],
                env={
                    "PYTHONIOENCODING": "utf-8",
                    "PYTHONUTF8": "1"
                },
                description="Virtual try-on and clothing catalog management"
            ))
        
        # Razorpay Server
        razorpay_key_id = os.getenv("RAZORPAY_KEY_ID")
        razorpay_key_secret = os.getenv("RAZORPAY_KEY_SECRET")
        disable_razorpay = os.getenv("DISABLE_RAZORPAY_MCP", "false").lower() == "true"
        
        if razorpay_key_id and razorpay_key_secret and not disable_razorpay:
            # Try different methods to connect to Razorpay MCP server
            import subprocess
            import base64
            
            # Check if we're in a Docker environment
            in_docker = os.path.exists('/.dockerenv') or os.getenv('DOCKER_ENV') == 'true'
            
            if in_docker:
                # In Docker environment, skip Razorpay for now if we can't use docker exec
                # Try using the remote Razorpay MCP server instead
                try:
                    import base64
                    # Generate merchant token for remote server
                    merchant_token = base64.b64encode(
                        f"{razorpay_key_id}:{razorpay_key_secret}".encode()
                    ).decode()
                    
                    # Check if we have the razorpay binary built into the container
                    razorpay_binary = "/app/razorpay-mcp-server"
                    if os.path.exists(razorpay_binary):
                        configs.append(ServerConfig(
                            name="Razorpay",
                            type=ServerType.RAZORPAY,
                            command=razorpay_binary,
                            args=["stdio"],
                            env={
                                "RAZORPAY_KEY_ID": razorpay_key_id,
                                "RAZORPAY_KEY_SECRET": razorpay_key_secret
                            },
                            description="Payment processing and order management (built-in binary)"
                        ))
                        logger.info("Using built-in Razorpay MCP server binary")
                    else:
                        logger.warning("Razorpay MCP server not available in Docker. Payment features will be disabled.")
                except Exception as e:
                    logger.warning(f"Failed to setup Razorpay in Docker: {e}")
            else:
                # Local development methods
                try:
                    # Method 1: Try Docker image (for local development)
                    result = subprocess.run(
                        ["docker", "images", "-q", "razorpay-mcp-server:latest"],
                        capture_output=True,
                        text=True
                    )
                    if result.stdout.strip():
                        configs.append(ServerConfig(
                            name="Razorpay",
                            type=ServerType.RAZORPAY,
                            command="docker",
                            args=[
                                "run", "--rm", "-i",
                                "-e", f"RAZORPAY_KEY_ID={razorpay_key_id}",
                                "-e", f"RAZORPAY_KEY_SECRET={razorpay_key_secret}",
                                "-e", "MODE=stdio",
                                "razorpay-mcp-server:latest"
                            ],
                            description="Payment processing and order management"
                        ))
                        logger.info("Using Docker-based Razorpay MCP server")
                    else:
                        raise Exception("Docker image not found")
                except:
                    # Method 2: Try remote MCP server via npx
                    try:
                        # Check if npx is available
                        npx_check = subprocess.run(
                            ["npx", "--version"],
                            capture_output=True,
                            text=True
                        )
                        if npx_check.returncode == 0:
                            # Generate merchant token for remote server
                            merchant_token = base64.b64encode(
                                f"{razorpay_key_id}:{razorpay_key_secret}".encode()
                            ).decode()
                            
                            configs.append(ServerConfig(
                                name="Razorpay",
                                type=ServerType.RAZORPAY,
                                command="npx",
                                args=[
                                    "mcp-remote",
                                    "https://mcp.razorpay.com/sse",
                                    "--header",
                                    f"Authorization: Bearer {merchant_token}"
                                ],
                                description="Payment processing and order management (remote)"
                            ))
                            logger.info("Using remote Razorpay MCP server via npx")
                        else:
                            raise Exception("npx not available")
                    except:
                        # Method 3: Try local binary if it exists
                        razorpay_binary = os.path.join(
                            os.path.dirname(__file__),
                            "razorpay-mcp-server",
                            "razorpay-mcp-server"
                        )
                        if os.path.exists(razorpay_binary):
                            configs.append(ServerConfig(
                                name="Razorpay",
                                type=ServerType.RAZORPAY,
                                command=razorpay_binary,
                                args=["stdio"],
                                env={
                                    "RAZORPAY_KEY_ID": razorpay_key_id,
                                    "RAZORPAY_KEY_SECRET": razorpay_key_secret
                                },
                                description="Payment processing and order management (local binary)"
                            ))
                            logger.info("Using local Razorpay MCP server binary")
                        else:
                            logger.warning("No suitable method found to run Razorpay MCP server. Skipping.")
        else:
            logger.warning("Razorpay credentials not configured. Skipping Razorpay server.")
        
        return configs
    
    async def _connect_to_server(self, config: ServerConfig) -> Optional[ServerConnection]:
        """Connect to a single MCP server"""
        try:
            # Create server parameters
            env = os.environ.copy()
            if config.env:
                env.update(config.env)
                
            server_params = StdioServerParameters(
                command=config.command,
                args=config.args,
                env=env
            )
            
            # Create stdio transport
            stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            
            stdio, write = stdio_transport
            
            # Create and initialize session
            session = await self.exit_stack.enter_async_context(
                ClientSession(stdio, write)
            )
            
            # Small delay for server startup
            await asyncio.sleep(0.5)
            
            # Initialize session
            try:
                await session.initialize()
            except Exception as e:
                if "Connection closed" in str(e):
                    logger.warning(f"Server {config.name} not ready, retrying...")
                    await asyncio.sleep(1.0)
                    await session.initialize()
                else:
                    raise
            
            # Get available tools
            response = await session.list_tools()
            available_tools = response.tools
            
            return ServerConnection(
                config=config,
                session=session,
                stdio=stdio,
                write=write,
                available_tools=available_tools
            )
            
        except Exception as e:
            logger.error(f"Failed to connect to {config.name}: {e}")
            return None
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Call a tool on the appropriate server"""
        # Find which server has this tool
        server_type = self.tool_mapping.get(tool_name)
        if not server_type:
            raise ValueError(f"Tool '{tool_name}' not found in any connected server")
        
        server = self.servers.get(server_type)
        if not server:
            raise RuntimeError(f"Server {server_type.value} is not connected")
        
        logger.info(f"Routing tool '{tool_name}' to {server.config.name} server")
        
        # Call the tool on the appropriate server
        return await server.session.call_tool(tool_name, arguments)
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get all available tools from all connected servers"""
        all_tools = []
        
        for server_type, server in self.servers.items():
            for tool in server.available_tools:
                # Add server prefix to tool name for clarity
                tool_info = {
                    "name": tool.name,
                    "server": server_type.value,
                    "description": tool.description or f"Tool from {server.config.name}",
                    "inputSchema": getattr(tool, 'inputSchema', {})
                }
                all_tools.append(tool_info)
        
        return all_tools
    
    def get_server_status(self) -> Dict[str, Any]:
        """Get status of all servers"""
        status = {
            "connected_servers": {},
            "total_tools": len(self.tool_mapping),
            "tool_mapping": {}
        }
        
        for server_type, server in self.servers.items():
            status["connected_servers"][server_type.value] = {
                "name": server.config.name,
                "description": server.config.description,
                "tools_count": len(server.available_tools),
                "tools": [tool.name for tool in server.available_tools]
            }
        
        # Group tools by server
        for tool_name, server_type in self.tool_mapping.items():
            server_name = server_type.value
            if server_name not in status["tool_mapping"]:
                status["tool_mapping"][server_name] = []
            status["tool_mapping"][server_name].append(tool_name)
        
        return status
    
    async def cleanup(self):
        """Clean up all server connections"""
        logger.info("Cleaning up MCP server manager...")
        try:
            await self.exit_stack.aclose()
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
        
        self.servers.clear()
        self.tool_mapping.clear()
        logger.info("Server manager cleanup complete")