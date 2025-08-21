import os
import json
import subprocess
import time
from typing import Dict, Any, List, Optional
from contextlib import AsyncExitStack
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import openai
from openai import AsyncAzureOpenAI
import structlog
import sys
import asyncio
import redis.asyncio as redis

from src.core.session_manager import SessionManager
from src.mcp.mcp_server_manager import MCPServerManager
from src.core.openai_manager import get_openai_manager


logger = structlog.get_logger()


class ClothingMCPClient:
    """MCP client for clothing try-on bot with multi-server support"""
    
    def __init__(self):
        self.openai_client: Optional[AsyncAzureOpenAI] = None
        self.session_manager: Optional[SessionManager] = None
        self.redis_client: Optional[redis.Redis] = None
        self.server_manager: Optional[MCPServerManager] = None
        self.available_tools = []
        self.initialized = False
        self._use_shared_openai = os.getenv("USE_SHARED_OPENAI_CLIENT", "true").lower() == "true"
        
        # Legacy attributes for backward compatibility
        self.session: Optional[ClientSession] = None
        self.server_path = os.path.join(
            os.path.dirname(__file__),
            "clothing_tryon_server.py"
        )
        self.exit_stack = AsyncExitStack()
        self.stdio = None
        self.write = None
    
    async def initialize(self):
        """Initialize MCP client and Azure OpenAI"""
        try:
            # Initialize Redis and SessionManager
            redis_host = os.getenv("REDIS_HOST", "localhost")
            redis_port = int(os.getenv("REDIS_PORT", 6379))
            redis_db = int(os.getenv("REDIS_DB", 0))
            
            self.redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
            self.session_manager = SessionManager(self.redis_client)
            
            logger.info("Session manager initialized")
            
            # Initialize Azure OpenAI
            if self._use_shared_openai:
                # Use shared OpenAI client for better connection reuse
                logger.info("Using shared OpenAI client")
                openai_manager = get_openai_manager()
                self.openai_client = openai_manager.get_async_client()
            else:
                # Create dedicated client (legacy behavior)
                api_key = os.getenv("OPENAI_API_KEY")
                azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
                api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
                
                if not api_key:
                    raise ValueError("OPENAI_API_KEY not set")
                if not azure_endpoint:
                    raise ValueError("AZURE_OPENAI_ENDPOINT not set")
                
                self.openai_client = AsyncAzureOpenAI(
                    api_key=api_key,
                    azure_endpoint=azure_endpoint,
                    api_version=api_version
                )
            
            # Initialize MCP Server Manager
            logger.info("Initializing MCP Server Manager...")
            self.server_manager = MCPServerManager()
            await self.server_manager.initialize()
            
            # Get server status
            status = self.server_manager.get_server_status()
            logger.info(f"Connected to {len(status['connected_servers'])} MCP servers")
            for server_name, server_info in status['connected_servers'].items():
                logger.info(f"  - {server_info['name']}: {server_info['tools_count']} tools")
            
            # Get all available tools for backward compatibility
            self.available_tools = []
            for tool_info in self.server_manager.get_available_tools():
                # Create a simple tool object for compatibility
                class SimpleTool:
                    def __init__(self, name, description):
                        self.name = name
                        self.description = description
                        
                tool = SimpleTool(tool_info['name'], tool_info['description'])
                self.available_tools.append(tool)
            
            logger.info(f"Total tools available: {len(self.available_tools)}")
            
            # For backward compatibility, set session to the clothing server session if available
            if hasattr(self.server_manager, 'servers'):
                from src.mcp.mcp_server_manager import ServerType
                clothing_server = self.server_manager.servers.get(ServerType.CLOTHING)
                if clothing_server:
                    self.session = clothing_server.session
                    self.stdio = clothing_server.stdio
                    self.write = clothing_server.write
            
            # Mark as initialized
            self.initialized = True
            
        except Exception as e:
            logger.error("MCP client initialization failed", error=str(e), exc_info=True)
            await self.cleanup()
            raise
    
    async def process_query(
        self,
        query: str,
        phone_number: str,
        uploaded_images: List[str] = None,
        request_id: str = None
    ) -> Dict[str, Any]:
        """Process user query with LLM and MCP tools
        
        Returns:
            Dict containing 'text' response and optional 'media_url' if generated by tools
        """
        # Import performance tracking utilities
        from src.core.performance_logger import (
            get_tracker, 
            StageType,
            async_track_operation
        )
        
        # Get performance tracker if available
        tracker = get_tracker(request_id) if request_id else None
        
        try:
            logger.info(f"Processing query: '{query[:50]}...' " if len(query) > 50 else f"Processing query: '{query}'",
                       request_id=request_id)
            
            # Check if this is a system order placement message
            if query.startswith("SYSTEM_ORDER_PLACEMENT:"):
                return await self._handle_system_order_placement(query, phone_number)
            
            # Check if payment was completed via webhook and add to conversation context
            await self._add_payment_completion_to_context(phone_number)
            
            # Get available tools
            tools = await self._get_available_tools()
            
            # Build conversation
            messages = await self._build_conversation(
                query=query,
                phone_number=phone_number,
                uploaded_images=uploaded_images,
                tools=tools
            )
            
            # Use vision-capable model for beauty image analysis
            deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT", "o4-mini")
            if uploaded_images:
                # Get session to check if beauty service is active
                session = await self.session_manager.get_session(phone_number)
                if 'beauty' in session.get('user_data', {}).get('user_active_services', []):
                    deployment_name = os.getenv("AZURE_OPENAI_VISION_DEPLOYMENT", "gpt-4o")
            
            # Track LLM processing stage
            if tracker:
                await tracker.async_time_stage(StageType.LLM_PROCESSING).__aenter__()
            
            # Initial API call
            logger.info(f"LLM API Call #1 - Model: {deployment_name}", request_id=request_id)
            
            # Start tracking LLM call
            if tracker:
                llm_call = tracker.start_llm_call(deployment_name)
            
            llm_start = time.time()
            response = await self.openai_client.chat.completions.create(
                model=deployment_name,
                messages=messages,
                tools=tools if tools else None,
                tool_choice="auto" if tools else None,
                max_completion_tokens=1000
            )
            llm_time = (time.time() - llm_start) * 1000
            
            assistant_message = response.choices[0].message
            
            # Track LLM call completion
            if tracker and response.usage:
                tool_calls = [tc.function.name for tc in assistant_message.tool_calls] if assistant_message.tool_calls else []
                tracker.complete_llm_call(
                    prompt_tokens=response.usage.prompt_tokens,
                    completion_tokens=response.usage.completion_tokens,
                    tool_calls=tool_calls
                )
            
            # Log token usage for monitoring
            if response.usage:
                logger.info(f"Token usage - Prompt: {response.usage.prompt_tokens}, "
                           f"Completion: {response.usage.completion_tokens}, "
                           f"Total: {response.usage.total_tokens}",
                           request_id=request_id)
            
            # Process response and handle tool calls in a loop
            iteration = 1
            generated_media_url = None  # Track any media URLs generated by tools
            while assistant_message.tool_calls and iteration < 5:
                logger.info(f"Processing {len(assistant_message.tool_calls)} tool calls...", request_id=request_id)
                
                # Track tool execution stage if not already in it
                if tracker and iteration == 1:
                    await tracker.async_time_stage(StageType.TOOL_EXECUTION).__aenter__()
                
                # Add assistant message with tool calls to conversation
                messages.append(assistant_message.model_dump())
                
                # Execute each tool call
                for tool_call in assistant_message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_args = json.loads(tool_call.function.arguments)
                    
                    logger.info(f"Calling tool: {tool_name}", request_id=request_id)
                    logger.debug(f"Arguments: {json.dumps(tool_args, indent=2)}")
                    
                    # Start tracking tool execution
                    if tracker:
                        # Determine server from tool mapping
                        server_type = "clothing"  # Default, we'll improve this
                        if hasattr(self.server_manager, 'tool_mapping'):
                            from src.mcp.mcp_server_manager import ServerType
                            mapped_server = self.server_manager.tool_mapping.get(tool_name)
                            if mapped_server:
                                server_type = mapped_server.value
                        
                        tool_exec = tracker.start_tool_execution(tool_name, server_type, tool_args)
                    
                    # Execute the tool
                    try:
                        result = await self._execute_tool(tool_name, tool_args, phone_number)
                        
                        # Debug: Log the actual result structure
                        logger.info(f"Tool {tool_name} result type: {type(result)}", request_id=request_id)
                        logger.info(f"Tool {tool_name} result content: {result}")
                        
                        # Track successful tool execution
                        media_url_generated = False
                        
                        # Extract media URL from virtual_tryon tool result
                        if tool_name == "virtual_tryon" and isinstance(result, dict):
                            if result.get("success") and "generated_image_url" in result:
                                generated_media_url = result["generated_image_url"]
                                media_url_generated = True
                                logger.info(f"Extracted media URL from virtual_tryon: {generated_media_url}", request_id=request_id)
                            else:
                                logger.warning(f"Virtual try-on result missing expected fields: {result}")
                        
                        # Complete tool tracking
                        if tracker:
                            tracker.complete_tool_execution(
                                result=result,
                                success=True,
                                media_url_generated=media_url_generated
                            )
                        
                        # Update conversation history after successful tool execution
                        await self._update_conversation_history_after_tool_call(phone_number, tool_name, tool_args, result)
                        
                        # Serialize the result
                        if isinstance(result, (dict, list, str, int, float, bool, type(None))):
                            tool_response = json.dumps(result)
                        else:
                            tool_response = str(result)
                        
                        logger.info(f"Tool {tool_name} completed", request_id=request_id)
                        
                    except Exception as e:
                        tool_response = json.dumps({"error": str(e)})
                        logger.error(f"Tool {tool_name} failed: {e}", request_id=request_id)
                        
                        # Track failed tool execution
                        if tracker:
                            tracker.complete_tool_execution(
                                success=False,
                                error=str(e)
                            )
                    
                    # Add tool result to conversation
                    messages.append({
                        "role": "tool",
                        "content": tool_response,
                        "tool_call_id": tool_call.id
                    })
                
                # Get next response from LLM
                iteration += 1
                logger.info(f"LLM API Call #{iteration}", request_id=request_id)
                
                # Start tracking next LLM call
                if tracker:
                    llm_call = tracker.start_llm_call(deployment_name)
                
                llm_start = time.time()
                response = await self.openai_client.chat.completions.create(
                    model=deployment_name,
                    messages=messages,
                    tools=tools if tools else None,
                    tool_choice="auto" if tools else None,
                    max_completion_tokens=1000
                )
                
                assistant_message = response.choices[0].message
                
                # Track LLM call completion
                if tracker and response.usage:
                    tool_calls = [tc.function.name for tc in assistant_message.tool_calls] if assistant_message.tool_calls else []
                    tracker.complete_llm_call(
                        prompt_tokens=response.usage.prompt_tokens,
                        completion_tokens=response.usage.completion_tokens,
                        tool_calls=tool_calls
                    )
                
                # Log token usage for monitoring
                if response.usage:
                    logger.info(f"Token usage (iteration {iteration}) - Prompt: {response.usage.prompt_tokens}, "
                               f"Completion: {response.usage.completion_tokens}, "
                               f"Total: {response.usage.total_tokens}",
                               request_id=request_id)
            
            # Close tracking stages if they were opened
            if tracker:
                # Close any open stages
                try:
                    await tracker.async_time_stage(StageType.LLM_PROCESSING).__aexit__(None, None, None)
                except:
                    pass
                try:
                    await tracker.async_time_stage(StageType.TOOL_EXECUTION).__aexit__(None, None, None)
                except:
                    pass
            
            # Return both text and media URL if available
            logger.info(f"Query processing complete - Total LLM calls: {iteration}", request_id=request_id)
            response_data = {
                "text": assistant_message.content or "I'll help you with that."
            }
            
            if generated_media_url:
                response_data["media_url"] = generated_media_url
                logger.info(f"Returning response with media URL: {generated_media_url}", request_id=request_id)
            
            return response_data
            
        except Exception as e:
            logger.error(f"Query processing error: {e}", exc_info=True)
            return {"text": "Sorry, I encountered an error. Please try again."}
    
    async def _get_available_tools(self) -> List[Dict[str, Any]]:
        """Get available MCP tools in OpenAI format"""
        openai_tools = []
        
        # List of problematic Razorpay tools to skip
        PROBLEMATIC_TOOLS = {
            'fetch_all_instant_settlements',
            'fetch_instant_settlement_with_id', 
            'create_instant_settlement',
            'fetch_settlement_recon_details'  # Also has expand array issue
        }
        
        if self.server_manager:
            # Get tools from server manager
            for tool_info in self.server_manager.get_available_tools():
                tool_name = tool_info['name']
                
                # Skip problematic tools
                if tool_name in PROBLEMATIC_TOOLS:
                    logger.warning(f"Skipping problematic tool: {tool_name}")
                    continue
                
                # Get the input schema
                input_schema = tool_info.get('inputSchema', {
                    "type": "object",
                    "properties": {},
                    "required": []
                })
                
                # Fix common schema issues
                input_schema = self._fix_schema_issues(input_schema, tool_name)
                
                function_def = {
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "description": tool_info['description'],
                        "parameters": input_schema
                    }
                }
                openai_tools.append(function_def)
        else:
            # Fallback to legacy method
            for tool in self.available_tools:
                # Convert MCP tool to OpenAI function format
                function_def = {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or f"Tool: {tool.name}",
                        "parameters": {
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    }
                }
                
                # Parse input schema if available
                if hasattr(tool, 'inputSchema') and tool.inputSchema:
                    schema = tool.inputSchema
                    if isinstance(schema, dict):
                        function_def["function"]["parameters"] = schema
                
                openai_tools.append(function_def)
        
        return openai_tools
    
    async def _build_conversation(
        self,
        query: str,
        phone_number: str,
        uploaded_images: List[str],
        tools: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Build conversation with complete session data"""
        # Load prompt
        prompt_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "core",
            "prompts",
            "clothing_bot_prompt.md"
        )
        
        with open(prompt_path, 'r', encoding='utf-8') as f:
            system_prompt = f.read()
        
        # Get complete session data from Redis
        session_data = {}
        try:
            session = await self.session_manager.get_session(phone_number)
            session_data = session  # Use complete session as is
        except Exception as e:
            logger.warning(f"Failed to get session: {e}")
            session_data = {}
        
        # Add uploaded images to context
        if uploaded_images:
            session_data["current_uploaded_images"] = uploaded_images
        
        # Build complete session context - pass entire session data as JSON
        session_context = f"""
## Complete Session Data:
```json
{json.dumps(session_data, indent=2)}
```

## Important Instructions:
- The above JSON contains ALL session data for the user
- Use update_session tool to modify any part of this data
- When updating specific services (fashion/beauty), use service_name parameter
- For nested updates, the tool supports deep merge by default
- Current uploaded images (if any) are in session_data["current_uploaded_images"]
"""
        
        # Build messages
        messages = [
            {
                "role": "system",
                "content": f"{system_prompt}\n\n{session_context}"
            }
        ]
        
        # Build user message
        if uploaded_images and len(uploaded_images) > 0:
            # Check if beauty service is active for image analysis
            if 'beauty' in session_data.get('user_data', {}).get('user_active_services', []):
                # Beauty service with image - include URL for face analysis
                image_url = uploaded_images[0]  # Use the first uploaded image
                if query:
                    # User sent both text and image
                    messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": query},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_url
                                }
                            }
                        ]
                    })
                else:
                    # User sent only image for beauty analysis
                    messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Please analyze my face and provide personalized beauty recommendations."},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_url
                                }
                            }
                        ]
                    })
            else:
                # Fashion service - just acknowledge the image upload
                if query:
                    # User sent both text and image
                    messages.append({"role": "user", "content": query})
                else:
                    # User sent only image - acknowledge it
                    messages.append({"role": "user", "content": "I've uploaded my photo for virtual try-on."})
        else:
            # Text-only message
            messages.append({"role": "user", "content": query})
        
        return messages
    
    async def _execute_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        phone_number: str
    ) -> Any:
        """Execute MCP tool with intelligent routing to appropriate server"""
        try:
            logger.info(f"Executing tool: {tool_name} with args: {arguments}")
            
            # Handle payment flow integration
            if tool_name in ["create_payment_link_for_order", "place_order"]:
                return await self._handle_payment_flow(tool_name, arguments, phone_number)
            
            # Use server manager for tool execution
            if self.server_manager:
                result = await self.server_manager.call_tool(tool_name, arguments)
            else:
                # Fallback to legacy single server mode
                if not self.session:
                    raise RuntimeError("No MCP session available")
                result = await self.session.call_tool(tool_name, arguments)
            
            # Log the result
            logger.info(f"Tool {tool_name} executed successfully")
            
            # Update conversation history after tool execution
            await self._update_conversation_history_after_tool_call(
                phone_number, tool_name, arguments, result
            )
            
            # Extract content based on result type
            if hasattr(result, 'content'):
                content = result.content
                logger.debug(f"Result has content attribute, type: {type(content)}")
                
                # If content is a list of TextContent objects, extract the text
                if isinstance(content, list) and len(content) > 0:
                    extracted_content = []
                    for item in content:
                        if hasattr(item, 'text'):
                            extracted_content.append(item.text)
                        elif hasattr(item, '__dict__'):
                            extracted_content.append(item.__dict__)
                        else:
                            extracted_content.append(str(item))
                    
                    # If single item, return it directly
                    if len(extracted_content) == 1:
                        try:
                            # Try to parse as JSON
                            return json.loads(extracted_content[0])
                        except:
                            return {"result": extracted_content[0]}
                    else:
                        return {"results": extracted_content}
                elif hasattr(content, 'text'):
                    try:
                        return json.loads(content.text)
                    except:
                        return {"result": content.text}
                else:
                    return {"result": str(content)}
            else:
                return {"result": str(result)}
                
        except Exception as e:
            logger.error(f"Tool execution failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": f"Tool execution failed: {str(e)}"
            }
    
    async def close(self):
        """Close MCP client"""
        await self.cleanup()
    
    
    async def _get_session_context(self, phone_number: str, uploaded_images: List[str]) -> str:
        """Get comprehensive session context from Redis including beauty and fashion services"""
        if not self.session_manager:
            # Fallback for cases where session manager isn't available
            return f"""
Current Session State:
- Phone: {phone_number}
- Has uploaded image: {bool(uploaded_images)}
- Uploaded images: {uploaded_images or []}
"""
        
        try:
            # Get session from Redis
            session = await self.session_manager.get_session(phone_number)
            
            # Check if new schema or old schema
            has_new_schema = "user_data" in session
            
            # Build comprehensive context
            context_parts = [f"Current Session State for {phone_number}:"]
            
            # User profile context (if available in new schema)
            if has_new_schema:
                user_data = session.get("user_data", {})
                active_services = user_data.get("user_active_services", ["fashion"])
                context_parts.append(f"- Active Services: {', '.join(active_services)}")
                
                # Add user physical profile if available
                physical_profile = user_data.get("user_physical_profile", {})
                if any(physical_profile.get(k) for k in ["skin_type", "skin_tone", "face_shape"]):
                    context_parts.append("\nUser Physical Profile:")
                    if physical_profile.get("skin_type"):
                        context_parts.append(f"- Skin Type: {physical_profile['skin_type']}")
                    if physical_profile.get("skin_tone"):
                        context_parts.append(f"- Skin Tone: {physical_profile['skin_tone']}")
                    if physical_profile.get("face_shape"):
                        context_parts.append(f"- Face Shape: {physical_profile['face_shape']}")
            
            # Fashion service context
            if has_new_schema and "fashion" in session:
                fashion_data = session["fashion"]
                fashion_state = fashion_data.get("service_state", "initial")
                context_parts.append(f"\nFashion Service:")
                context_parts.append(f"- State: {fashion_state}")
                
                # Get browsing/tryon/order states from fashion service
                browsing_state = fashion_data.get('browsing_state', {})
                tryon_state = fashion_data.get('tryon_state', {})
                order_state = fashion_data.get('order_state', {})
            else:
                # Legacy schema
                conversation_flow_state = session.get('conversation_flow_state', 'initial')
                context_parts.append(f"- Conversation Flow: {conversation_flow_state}")
                browsing_state = session.get('browsing_state', {})
                tryon_state = session.get('tryon_state', {})
                order_state = session.get('order_state', {})
            
            # Handle uploaded images
            context_parts.append(f"- Has uploaded image: {bool(uploaded_images or tryon_state.get('user_image_uploaded'))}")
            
            if uploaded_images:
                context_parts.append(f"- Current uploaded images: {uploaded_images}")
                # Add explicit instruction for the LLM
                context_parts.append("- IMPORTANT: Use the EXACT URL from uploaded_images[0] when calling virtual_tryon!")
            
            if tryon_state.get('user_image_url'):
                context_parts.append(f"- Session user image: {tryon_state['user_image_url']}")
            
            # Beauty service context (if available)
            if has_new_schema and "beauty" in session:
                beauty_data = session["beauty"]
                beauty_state = beauty_data.get("service_state", "initial")
                
                if beauty_state != "initial" or "beauty" in user_data.get("user_active_services", []):
                    context_parts.append(f"\nBeauty Service:")
                    context_parts.append(f"- State: {beauty_state}")
                    
                    # Face analysis context
                    face_analysis = beauty_data.get("face_analysis", {})
                    if face_analysis.get("analysis_results"):
                        context_parts.append("- Face analysis completed: Yes")
                        if face_analysis.get("timestamp"):
                            context_parts.append(f"- Analysis timestamp: {face_analysis['timestamp']}")
                    
                    # Consultation context
                    consultation = beauty_data.get("consultation_data", {})
                    if consultation.get("consultation_type"):
                        context_parts.append(f"- Consultation type: {consultation['consultation_type']}")
                    if consultation.get("skin_concerns"):
                        context_parts.append(f"- Skin concerns: {', '.join(consultation['skin_concerns'])}")
                    
                    # Recommendations context
                    if beauty_data.get("recommendations"):
                        context_parts.append(f"- Has beauty recommendations: Yes ({len(beauty_data['recommendations'])} products)")
            
            # Selected item context
            selected_item = browsing_state.get('selected_item')
            if selected_item:
                context_parts.extend([
                    "\nSelected Item Details:",
                    f"- SKU: {selected_item.get('sku', 'Unknown')}",
                    f"- Name: {selected_item.get('name', 'Unknown')}",
                    f"- Category: {selected_item.get('category', 'Unknown')}",
                    f"- Price: ${selected_item.get('price', '0.00')}",
                    f"- Image URL: {selected_item.get('main_image_url', 'None')}"
                ])
            
            # Browsing context
            if browsing_state.get('current_category'):
                context_parts.append(f"\nBrowsing Context:")
                context_parts.append(f"- Current category: {browsing_state['current_category']}")
            
            if browsing_state.get('last_shown_items'):
                context_parts.append(f"- Last shown items count: {len(browsing_state['last_shown_items'])}")
            
            # Try-on context
            if tryon_state.get('user_image_uploaded') or tryon_state.get('awaiting_user_image'):
                context_parts.append(f"\nTry-On State:")
                context_parts.append(f"- User image uploaded: {tryon_state.get('user_image_uploaded', False)}")
                context_parts.append(f"- Awaiting user image: {tryon_state.get('awaiting_user_image', False)}")
                if tryon_state.get('last_tryon_result'):
                    context_parts.append(f"- Last try-on result available: Yes")
            
            # Order context
            selected_items = order_state.get('selected_items', [])
            if selected_items:
                context_parts.append(f"\nOrder Context:")
                context_parts.append(f"- Items in cart: {len(selected_items)}")
                context_parts.append(f"- Ready to order: {order_state.get('ready_to_order', False)}")
            
            # User context
            if has_new_schema:
                user_info = user_data.get("user_info", {})
                if user_info.get('name'):
                    context_parts.append(f"\nUser Details:")
                    context_parts.append(f"- Name: {user_info['name']}")
            else:
                user_details = session.get('user_details', {})
                if user_details.get('name'):
                    context_parts.append(f"\nUser Details:")
                    context_parts.append(f"- Name: {user_details['name']}")
            
            # Conversation history context
            if has_new_schema and "conversation_data" in session:
                history = session["conversation_data"].get("history", [])
                message_count = session["conversation_data"].get("message_count", 0)
            else:
                history = session.get('conversation_history', [])
                message_count = len(history)
            
            if history:
                context_parts.append(f"\nConversation History:")
                context_parts.append(f"- Total messages: {message_count}")
                # Add last few messages for context
                recent_messages = history[-3:] if len(history) > 3 else history
                for i, msg in enumerate(recent_messages, 1):
                    role = msg.get('role', 'unknown')
                    content_preview = msg.get('content', '')[:50]
                    context_parts.append(f"  {i}. {role}: {content_preview}...")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Failed to get session context: {e}")
            # Fallback context
            return f"""
Current Session State:
- Phone: {phone_number}
- Has uploaded image: {bool(uploaded_images)}
- Uploaded images: {uploaded_images or []}
- Note: Session context retrieval failed
"""
    
    async def _update_conversation_history_after_tool_call(self, phone_number: str, tool_name: str, tool_args: Dict[str, Any], tool_result: Any):
        """Update conversation history after tool execution via update_session tool"""
        try:
            # List of significant tools to track in conversation history
            significant_tools = [
                "get_cloth_product", "virtual_tryon", "place_order",  # Fashion tools
                "beauty_consultation", "analyze_face_features", "get_beauty_products",  # Beauty tools
                "get_beauty_product_recommendations", "store_face_analysis_result"
            ]
            
            if tool_name in significant_tools:
                # Create a brief summary of the tool call for conversation context
                summary = ""
                if tool_name == "get_cloth_product":
                    summary = f"[Showed clothing catalog"
                    if tool_args.get('category'):
                        summary += f" - category: {tool_args['category']}"
                    summary += "]"
                    
                elif tool_name == "virtual_tryon":
                    summary = f"[Generated virtual try-on for {tool_args.get('product_sku', 'selected item')}]"
                    
                elif tool_name == "place_order":
                    summary = f"[Placed order for {len(tool_args.get('items', []))} item(s)]"
                    
                elif tool_name == "beauty_consultation":
                    consultation_type = tool_args.get('consultation_type', 'general')
                    summary = f"[Started {consultation_type} beauty consultation]"
                    
                elif tool_name == "analyze_face_features":
                    summary = "[Analyzed face features for personalized recommendations]"
                    
                elif tool_name == "get_beauty_products":
                    category = tool_args.get('category', 'beauty')
                    summary = f"[Showed {category} beauty products]"
                    
                elif tool_name == "get_beauty_product_recommendations":
                    summary = "[Provided personalized beauty product recommendations]"
                    
                elif tool_name == "store_face_analysis_result":
                    summary = "[Stored face analysis results for future recommendations]"
                
                # Update conversation history via update_session tool
                if summary and self.server_manager:
                    update_args = {
                        "phone_number": phone_number,
                        "updates": {
                            "conversation_data": {
                                "history": [{
                                    "role": "assistant",
                                    "content": summary,
                                    "timestamp": datetime.utcnow().isoformat()
                                }]
                            }
                        },
                        "update_mode": "merge"
                    }
                    
                    await self.server_manager.call_tool("update_session", update_args)
                    logger.info(f"Updated conversation history via server", 
                               phone=phone_number, 
                               tool=tool_name)
        
        except Exception as e:
            logger.error(f"Failed to update conversation history after tool call: {e}")
    
    async def _handle_system_order_placement(self, query: str, phone_number: str) -> Dict[str, Any]:
        """Handle system order placement messages from Twilio webhook"""
        try:
            logger.info(f"Handling system order placement for {phone_number}")
            
            # Get session data
            session = await self.session_manager.get_session(phone_number)
            order_state = session.get('order_state', {})
            selected_items = order_state.get('selected_items', [])
            payment_completed = session.get('payment_completed', {})
            
            if not selected_items:
                logger.error(f"No selected items found for system order placement: {phone_number}")
                return {
                    "text": "⚠️ Payment received but no order items found. Please contact support.",
                    "media_url": None
                }
            
            # Ensure session has proper payment state before calling place_order
            if payment_completed.get('status') == 'completed':
                # Update conversation flow to indicate webhook-initiated order
                session['conversation_flow_state'] = 'payment_webhook_order_placement'
                await self.session_manager.update_session(phone_number, session)
            
            # Prepare place_order arguments
            place_order_args = {
                "phone_number": phone_number,
                "items": selected_items,
                "delivery_address": order_state.get('delivery_address', 'Delhi'),
                "contact_info": {
                    "name": order_state.get('customer_name', 'Yathrath'),
                    "phone": phone_number
                }
            }
            
            # Call place_order tool
            logger.info(f"Calling place_order tool for system order placement: {phone_number}")
            order_result = await self._execute_tool('place_order', place_order_args, phone_number)
            
            if order_result.get('success'):
                order_id = order_result.get('order_id')
                payment_amount = payment_completed.get('amount', 0)
                
                # Clear payment completion flag
                if 'payment_completed' in session:
                    session['payment_completed']['order_placed'] = True
                    await self.session_manager.update_session(phone_number, session)
                
                # Add order confirmation to conversation history
                await self.session_manager.add_to_conversation_history(
                    phone_number,
                    "assistant",
                    f"Order #{order_id} has been successfully placed after payment confirmation."
                )
                
                confirmation_msg = f"🎉 Order Confirmed!\n\nYour order #{order_id} has been successfully placed!\n\nPayment: ₹{payment_amount}\nDelivery: 3-5 business days\n\nThank you for your purchase! 🛍️"
                
                return {
                    "text": confirmation_msg,
                    "media_url": None
                }
            else:
                logger.error(f"Failed to place order via system placement: {order_result}")
                return {
                    "text": "⚠️ Payment received but order placement failed. Our team will contact you shortly to resolve this.",
                    "media_url": None
                }
                
        except Exception as e:
            logger.error(f"Error in system order placement: {e}", exc_info=True)
            return {
                "text": "⚠️ We encountered an issue processing your order. Our team will contact you shortly.",
                "media_url": None
            }
    
    async def _add_payment_completion_to_context(self, phone_number: str) -> None:
        """Add payment completion info to conversation context for LLM to handle"""
        try:
            session = await self.session_manager.get_session(phone_number)
            payment_completed = session.get('payment_completed')
            
            if payment_completed and payment_completed.get('ready_for_order_placement'):
                logger.info(f"Payment completion detected for {phone_number}, adding to LLM context")
                
                payment_amount = payment_completed.get('amount', 0)
                payment_id = payment_completed.get('payment_id', 'N/A')
                
                # Add payment completion message to conversation history
                # This will inform the LLM that payment was received and order should be placed
                payment_message = f"SYSTEM: Payment of ₹{payment_amount} has been successfully received (Payment ID: {payment_id}). The customer's order is ready to be placed. Please call the place_order tool to complete the order and provide confirmation to the customer."
                
                await self.session_manager.add_to_conversation_history(
                    phone_number,
                    "system",
                    payment_message
                )
                
                # Mark that we've notified the LLM about payment completion
                session['payment_completed']['llm_notified'] = True
                await self.session_manager.update_session(phone_number, session)
                
                logger.info(f"Payment completion context added for LLM processing: {phone_number}")
            
        except Exception as e:
            logger.error(f"Error adding payment completion to context: {e}", exc_info=True)
    
    async def _handle_payment_flow(self, tool_name: str, arguments: Dict[str, Any], phone_number: str) -> Dict[str, Any]:
        """Handle payment flow by coordinating between clothing and Razorpay MCP servers"""
        try:
            logger.info(f"Handling payment flow for tool: {tool_name}")
            
            if tool_name == "create_payment_link_for_order":
                # Step 1: Get order details from session
                session = await self.session_manager.get_session(phone_number)
                order_state = session.get('order_state', {})
                selected_items = order_state.get('selected_items', [])
                
                if not selected_items:
                    return {
                        "error": True,
                        "message": "No items selected for order. Please select items first."
                    }
                
                # Step 2: Calculate total amount
                total_amount = 0
                for item in selected_items:
                    price = float(item.get('price', 0))
                    quantity = int(item.get('quantity', 1))
                    total_amount += price * quantity
                
                # Convert to paise (smallest currency unit)
                amount_paise = int(total_amount * 100)
                
                # Step 3: Create payment link using Razorpay MCP server
                payment_link_args = {
                    "amount": amount_paise,
                    "currency": "INR",
                    "description": f"Order payment for {len(selected_items)} item(s)",
                    "reference_id": arguments.get('order_id', f"ORDER_{int(time.time())}"),
                    "customer_contact": phone_number,
                    "notify_sms": True,
                    "callback_url": os.getenv('PAYMENT_CALLBACK_URL', 'https://your-domain.com/payment-success')
                }
                
                # Call Razorpay MCP server to create payment link
                payment_result = await self.server_manager.call_tool("create_payment_link", payment_link_args)
                
                if payment_result and hasattr(payment_result, 'content'):
                    # Extract payment link data
                    content = payment_result.content
                    if isinstance(content, list) and len(content) > 0:
                        payment_data = json.loads(content[0].text)
                    else:
                        payment_data = json.loads(content.text)
                    
                    # Step 4: Store payment info in session
                    payment_info = {
                        "payment_link_id": payment_data.get('id'),
                        "payment_link_url": payment_data.get('short_url'),
                        "amount": total_amount,
                        "currency": "INR",
                        "status": "created",
                        "order_items": selected_items
                    }
                    
                    # Update session with payment info
                    await self.session_manager.update_session(phone_number, {
                        "payment_state": payment_info,
                        "conversation_flow_state": "awaiting_payment"
                    })
                    
                    return {
                        "success": True,
                        "payment_link_url": payment_data.get('short_url'),
                        "payment_link_id": payment_data.get('id'),
                        "amount": total_amount,
                        "message": f"Payment link created for ₹{total_amount}. Please complete payment to proceed."
                    }
                else:
                    return {
                        "error": True,
                        "message": "Failed to create payment link. Please try again."
                    }
            
            elif tool_name == "place_order":
                # Step 1: Get fresh session from Redis to ensure we have latest payment status
                session = await self.session_manager.get_session(phone_number)
                payment_completed = session.get('payment_completed', {})
                payment_state = session.get('payment_state', {})
                
                # Check both payment_completed (from webhook) and payment_state (from payment flow)
                is_payment_completed = (
                    payment_completed.get('status') == 'completed' or 
                    payment_completed.get('ready_for_order_placement') == True or
                    payment_state.get('status') == 'completed'
                )
                
                if not is_payment_completed:
                    # If we're being called from webhook after payment, skip this check
                    # The webhook already verified payment
                    if "webhook" in session.get('conversation_flow_state', ''):
                        logger.info("Skipping payment check for webhook-initiated order")
                    else:
                        return {
                            "error": True,
                            "message": "Payment not completed. Please complete payment first."
                        }
                
                # Step 2: Use the original place_order tool from clothing server
                # This will create the actual order in the system
                tool_result = await self.server_manager.call_tool("place_order", arguments)
                
                # Extract the actual result from CallToolResult object
                if hasattr(tool_result, 'content'):
                    content = tool_result.content
                    if isinstance(content, list) and len(content) > 0:
                        # Parse the result from content
                        try:
                            if hasattr(content[0], 'text'):
                                order_result = json.loads(content[0].text)
                            else:
                                order_result = {"error": True, "message": "Invalid tool result format"}
                        except:
                            order_result = {"result": str(content[0])}
                    else:
                        order_result = {"error": True, "message": "No content in tool result"}
                else:
                    order_result = {"error": True, "message": "Invalid tool result"}
                
                # Step 3: Update session to mark order as placed
                if order_result and not order_result.get('error'):
                    # Update session with order details
                    update_data = {
                        "conversation_flow_state": "order_placed",
                        "last_order_id": order_result.get('order_id')
                    }
                    
                    # Clear payment state after successful order
                    if 'payment_completed' in session:
                        session['payment_completed']['order_placed'] = True
                        await self.session_manager.update_session(phone_number, session)
                    else:
                        await self.session_manager.update_session(phone_number, update_data)
                
                return order_result
            
            else:
                return {
                    "error": True,
                    "message": f"Unknown payment flow tool: {tool_name}"
                }
                
        except Exception as e:
            logger.error(f"Payment flow error: {e}", exc_info=True)
            return {
                "error": True,
                "message": f"Payment processing failed: {str(e)}"
            }
    
    def _fix_schema_issues(self, schema: Dict[str, Any], tool_name: str) -> Dict[str, Any]:
        """Fix common schema issues that cause OpenAI API errors
        
        Args:
            schema: The input schema to fix
            tool_name: Name of the tool (for logging)
            
        Returns:
            Fixed schema
        """
        try:
            # Ensure basic structure
            if not isinstance(schema, dict):
                logger.warning(f"Tool {tool_name} has non-dict schema, using default")
                return {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            
            # Ensure it has type
            if "type" not in schema:
                schema["type"] = "object"
            
            # Fix properties if it's an object
            if schema["type"] == "object":
                if "properties" not in schema:
                    schema["properties"] = {}
                
                # Fix array properties without items
                if isinstance(schema.get("properties"), dict):
                    for prop_name, prop_schema in schema["properties"].items():
                        if isinstance(prop_schema, dict) and prop_schema.get("type") == "array":
                            if "items" not in prop_schema:
                                logger.warning(f"Fixed missing items in array property '{prop_name}' for tool '{tool_name}'")
                                prop_schema["items"] = {"type": "string"}  # Default to string array
            
            # Ensure required is a list
            if "required" in schema and not isinstance(schema["required"], list):
                schema["required"] = []
            elif "required" not in schema:
                schema["required"] = []
            
            return schema
            
        except Exception as e:
            logger.error(f"Error fixing schema for tool {tool_name}: {e}")
            # Return a safe default schema
            return {
                "type": "object",
                "properties": {},
                "required": []
            }
    
    async def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up MCP client...")
        
        # Clean up server manager
        if self.server_manager:
            try:
                await self.server_manager.cleanup()
            except Exception as e:
                logger.error("Error cleaning up server manager", error=str(e))
        
        # Clean up legacy exit stack
        try:
            if hasattr(self, 'exit_stack') and self.exit_stack:
                await self.exit_stack.aclose()
        except Exception as e:
            # This error is expected when cleanup is called from a different task
            if "Attempted to exit cancel scope" not in str(e):
                logger.error("Error during cleanup", error=str(e))
            else:
                logger.debug("Exit stack cleanup skipped - different task context")
        
        # Close Redis connection
        if self.redis_client:
            try:
                await self.redis_client.aclose()
            except Exception as e:
                logger.error("Error closing Redis connection", error=str(e))
        
        logger.info("Cleanup complete")