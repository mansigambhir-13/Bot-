#!/usr/bin/env python3
"""
Enhanced Beauty & Fashion MCP Client
Integrates with the Enhanced Beauty & Clothing MCP Server for comprehensive beauty consultation and fashion try-on
"""

import os
import json
import subprocess
import time
from typing import Dict, Any, List, Optional
from contextlib import AsyncExitStack
from dotenv import load_dotenv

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

logger = structlog.get_logger()


class BeautyFashionMCPClient:
    """Enhanced MCP client for beauty consultation and fashion try-on with multi-server support"""
    
    def __init__(self):
        self.openai_client: Optional[AsyncAzureOpenAI] = None
        self.session_manager: Optional[SessionManager] = None
        self.redis_client: Optional[redis.Redis] = None
        self.server_manager: Optional[MCPServerManager] = None
        self.available_tools = []
        
        # Legacy attributes for backward compatibility
        self.session: Optional[ClientSession] = None
        self.server_path = os.path.join(
            os.path.dirname(__file__),
            "enhanced_beauty_fashion_server.py"  # Updated server path
        )
        self.exit_stack = AsyncExitStack()
        self.stdio = None
        self.write = None
    
    async def initialize(self):
        """Initialize Enhanced Beauty & Fashion MCP client and Azure OpenAI"""
        try:
            # Initialize Redis and SessionManager
            redis_host = os.getenv("REDIS_HOST", "localhost")
            redis_port = int(os.getenv("REDIS_PORT", 6379))
            redis_db = int(os.getenv("REDIS_DB", 0))
            
            self.redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
            self.session_manager = SessionManager(self.redis_client)
            
            logger.info("Enhanced Beauty & Fashion session manager initialized")
            
            # Initialize Azure OpenAI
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
            
            # Initialize MCP Server Manager for Enhanced Beauty & Fashion
            logger.info("Initializing Enhanced Beauty & Fashion MCP Server Manager...")
            self.server_manager = MCPServerManager()
            await self.server_manager.initialize()
            
            # Get server status
            status = self.server_manager.get_server_status()
            logger.info(f"Connected to {len(status['connected_servers'])} Enhanced MCP servers")
            for server_name, server_info in status['connected_servers'].items():
                logger.info(f"  - {server_info['name']}: {server_info['tools_count']} tools")
            
            # Get all available tools for beauty and fashion
            self.available_tools = []
            beauty_tools = []
            fashion_tools = []
            
            for tool_info in self.server_manager.get_available_tools():
                # Create a simple tool object for compatibility
                class SimpleTool:
                    def __init__(self, name, description):
                        self.name = name
                        self.description = description
                        
                tool = SimpleTool(tool_info['name'], tool_info['description'])
                self.available_tools.append(tool)
                
                # Categorize tools
                if any(keyword in tool_info['name'].lower() for keyword in ['beauty', 'face', 'makeup', 'consultation']):
                    beauty_tools.append(tool_info['name'])
                elif any(keyword in tool_info['name'].lower() for keyword in ['cloth', 'tryon', 'virtual', 'fashion']):
                    fashion_tools.append(tool_info['name'])
            
            logger.info(f"Total tools available: {len(self.available_tools)}")
            logger.info(f"Beauty tools: {beauty_tools}")
            logger.info(f"Fashion tools: {fashion_tools}")
            
            # For backward compatibility, set session to the enhanced server session if available
            if hasattr(self.server_manager, 'servers'):
                from src.mcp.mcp_server_manager import ServerType
                enhanced_server = self.server_manager.servers.get(ServerType.ENHANCED_BEAUTY_FASHION)
                if enhanced_server:
                    self.session = enhanced_server.session
                    self.stdio = enhanced_server.stdio
                    self.write = enhanced_server.write
            
        except Exception as e:
            logger.error("Enhanced Beauty & Fashion MCP client initialization failed", error=str(e), exc_info=True)
            await self.cleanup()
            raise
    
    async def process_query(
        self,
        query: str,
        phone_number: str,
        uploaded_images: List[str] = None
    ) -> Dict[str, Any]:
        """Process user query with enhanced beauty and fashion capabilities
        
        Returns:
            Dict containing 'text' response and optional 'media_url' if generated by tools
        """
        try:
            logger.info(f"Processing enhanced query: '{query[:50]}...' " if len(query) > 50 else f"Processing enhanced query: '{query}'")
            
            # Detect query type for enhanced routing
            query_type = self._detect_query_type(query)
            logger.info(f"Detected query type: {query_type}")
            
            # Check if this is a system order placement message
            if query.startswith("SYSTEM_ORDER_PLACEMENT:"):
                return await self._handle_system_order_placement(query, phone_number)
            
            # Check if payment was completed via webhook and add to conversation context
            await self._add_payment_completion_to_context(phone_number)
            
            # Get available tools with enhanced filtering
            tools = await self._get_available_tools(query_type)
            
            # Build conversation with enhanced context
            messages = await self._build_enhanced_conversation(
                query=query,
                phone_number=phone_number,
                uploaded_images=uploaded_images,
                tools=tools,
                query_type=query_type
            )
            
            deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT", "o4-mini")
            
            # Initial API call
            logger.info(f"Enhanced LLM API Call #1 - Model: {deployment_name}, Query Type: {query_type}")
            response = await self.openai_client.chat.completions.create(
                model=deployment_name,
                messages=messages,
                tools=tools if tools else None,
                tool_choice="auto" if tools else None,
                max_completion_tokens=1500  # Increased for detailed beauty consultations
            )
            
            assistant_message = response.choices[0].message
            
            # Process response and handle tool calls in a loop
            iteration = 1
            generated_media_url = None  # Track any media URLs generated by tools
            face_analysis_data = None  # Track face analysis results
            beauty_recommendations = None  # Track beauty recommendations
            
            while assistant_message.tool_calls and iteration < 5:
                logger.info(f"Processing {len(assistant_message.tool_calls)} tool calls for {query_type}...")
                
                # Add assistant message with tool calls to conversation
                messages.append(assistant_message.model_dump())
                
                # Execute each tool call
                for tool_call in assistant_message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_args = json.loads(tool_call.function.arguments)
                    
                    logger.info(f"Calling enhanced tool: {tool_name}")
                    logger.debug(f"Arguments: {json.dumps(tool_args, indent=2)}")
                    
                    # Execute the tool with enhanced handling
                    try:
                        result = await self._execute_enhanced_tool(tool_name, tool_args, phone_number, query_type)
                        
                        # Debug: Log the actual result structure
                        logger.info(f"Enhanced tool {tool_name} result type: {type(result)}")
                        logger.info(f"Enhanced tool {tool_name} result content: {result}")
                        
                        # Extract media URL from virtual_tryon tool result
                        if tool_name == "virtual_tryon" and isinstance(result, dict):
                            if result.get("success") and "generated_image_url" in result:
                                generated_media_url = result["generated_image_url"]
                                logger.info(f"Extracted media URL from virtual_tryon: {generated_media_url}")
                            else:
                                logger.warning(f"Virtual try-on result missing expected fields: {result}")
                        
                        # Extract face analysis data
                        if tool_name == "analyze_face_features" and isinstance(result, dict):
                            if result.get("success") and "analysis_context" in result:
                                face_analysis_data = result["analysis_context"]
                                logger.info("Face analysis data prepared for LLM processing")
                        
                        # Extract beauty recommendations
                        if tool_name in ["get_beauty_product_recommendations", "beauty_consultation"] and isinstance(result, dict):
                            if result.get("success"):
                                beauty_recommendations = result
                                logger.info(f"Beauty recommendations extracted from {tool_name}")
                        
                        # Update conversation history after successful tool execution
                        await self._update_enhanced_conversation_history(phone_number, tool_name, tool_args, result, query_type)
                        
                        # Serialize the result
                        if isinstance(result, (dict, list, str, int, float, bool, type(None))):
                            tool_response = json.dumps(result)
                        else:
                            tool_response = str(result)
                        
                        logger.info(f"Enhanced tool {tool_name} completed for {query_type}")
                        
                    except Exception as e:
                        tool_response = json.dumps({"error": str(e)})
                        logger.error(f"Enhanced tool {tool_name} failed: {e}")
                    
                    # Add tool result to conversation
                    messages.append({
                        "role": "tool",
                        "content": tool_response,
                        "tool_call_id": tool_call.id
                    })
                
                # Get next response from LLM
                iteration += 1
                logger.info(f"Enhanced LLM API Call #{iteration}")
                
                response = await self.openai_client.chat.completions.create(
                    model=deployment_name,
                    messages=messages,
                    tools=tools if tools else None,
                    tool_choice="auto" if tools else None,
                    max_completion_tokens=1500
                )
                
                assistant_message = response.choices[0].message
            
            # Return enhanced response with appropriate data
            logger.info(f"Enhanced query processing complete - Total LLM calls: {iteration}, Query Type: {query_type}")
            response_data = {
                "text": assistant_message.content or "I'll help you with that.",
                "query_type": query_type
            }
            
            if generated_media_url:
                response_data["media_url"] = generated_media_url
                logger.info(f"Returning response with media URL: {generated_media_url}")
            
            # Add additional data based on query type
            if query_type == "beauty" and beauty_recommendations:
                response_data["beauty_data"] = beauty_recommendations
            elif query_type == "fashion" and generated_media_url:
                response_data["fashion_data"] = {"tryon_result": generated_media_url}
            elif query_type == "integrated":
                response_data["integrated_data"] = {
                    "has_face_analysis": bool(face_analysis_data),
                    "has_tryon": bool(generated_media_url),
                    "has_beauty_recommendations": bool(beauty_recommendations)
                }
            
            return response_data
            
        except Exception as e:
            logger.error(f"Enhanced query processing error: {e}", exc_info=True)
            return {"text": "Sorry, I encountered an error. Please try again.", "query_type": "error"}
    
    def _detect_query_type(self, query: str) -> str:
        """Detect if query is beauty-focused, fashion-focused, or integrated"""
        query_lower = query.lower()
        
        beauty_keywords = [
            'makeup', 'foundation', 'lipstick', 'eyeshadow', 'skincare', 'beauty', 
            'consultation', 'face', 'skin tone', 'complexion', 'mascara', 'eyeliner',
            'blush', 'concealer', 'primer', 'moisturizer', 'serum', 'cleanser'
        ]
        
        fashion_keywords = [
            'clothing', 'clothes', 'shirt', 'dress', 'pants', 'tryon', 'try-on',
            'virtual', 'outfit', 'fashion', 'style', 'wear', 'size', 'color matching'
        ]
        
        beauty_score = sum(1 for keyword in beauty_keywords if keyword in query_lower)
        fashion_score = sum(1 for keyword in fashion_keywords if keyword in query_lower)
        
        if beauty_score > 0 and fashion_score > 0:
            return "integrated"  # Both beauty and fashion
        elif beauty_score > fashion_score:
            return "beauty"
        elif fashion_score > beauty_score:
            return "fashion"
        else:
            return "general"  # Neither or unclear
    
    async def _get_available_tools(self, query_type: str = "general") -> List[Dict[str, Any]]:
        """Get available MCP tools in OpenAI format with enhanced filtering based on query type"""
        openai_tools = []
        
        # List of problematic tools to skip (from original client)
        PROBLEMATIC_TOOLS = {
            'fetch_all_instant_settlements',
            'fetch_instant_settlement_with_id', 
            'create_instant_settlement',
            'fetch_settlement_recon_details'
        }
        
        # Tool categories for enhanced filtering
        BEAUTY_TOOLS = {
            'beauty_consultation', 'analyze_face_features', 'get_beauty_products',
            'get_beauty_product_recommendations', 'store_face_analysis_result'
        }
        
        FASHION_TOOLS = {
            'virtual_tryon', 'get_cloth_product', 'place_order', 'update_session'
        }
        
        UNIVERSAL_TOOLS = {
            'update_session', 'place_order'  # These can be used for both workflows
        }
        
        if self.server_manager:
            # Get tools from server manager
            for tool_info in self.server_manager.get_available_tools():
                tool_name = tool_info['name']
                
                # Skip problematic tools
                if tool_name in PROBLEMATIC_TOOLS:
                    logger.warning(f"Skipping problematic tool: {tool_name}")
                    continue
                
                # Filter tools based on query type for efficiency
                if query_type == "beauty" and tool_name not in BEAUTY_TOOLS and tool_name not in UNIVERSAL_TOOLS:
                    continue
                elif query_type == "fashion" and tool_name not in FASHION_TOOLS and tool_name not in UNIVERSAL_TOOLS:
                    continue
                # For "integrated" and "general", include all tools
                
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
                        "description": tool.description or f"Enhanced tool: {tool.name}",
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
        
        logger.info(f"Filtered {len(openai_tools)} tools for query type: {query_type}")
        return openai_tools
    
    async def _build_enhanced_conversation(
        self,
        query: str,
        phone_number: str,
        uploaded_images: List[str],
        tools: List[Dict[str, Any]],
        query_type: str
    ) -> List[Dict[str, Any]]:
        """Build conversation with enhanced beauty and fashion context"""
        # Load enhanced prompt
        prompt_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "core",
            "prompts",
            "enhanced_beauty_fashion_prompt.md"  # Enhanced prompt file
        )
        
        # Fallback to original prompt if enhanced one doesn't exist
        if not os.path.exists(prompt_path):
            prompt_path = os.path.join(
                os.path.dirname(__file__),
                "..",
                "core",
                "prompts",
                "clothing_bot_prompt.md"
            )
        
        with open(prompt_path, 'r', encoding='utf-8') as f:
            system_prompt = f.read()
        
        # Get enhanced session context from Redis
        session_context = await self._get_enhanced_session_context(phone_number, uploaded_images, query_type)
        
        # Add query type specific instructions
        query_specific_context = self._get_query_specific_context(query_type)
        
        # Build messages
        messages = [
            {
                "role": "system",
                "content": f"{system_prompt}\n\n{session_context}\n\n{query_specific_context}"
            }
        ]
        
        # Check for uploaded images with enhanced processing
        if uploaded_images and len(uploaded_images) > 0:
            # Download and encode image if it's a URL
            image_url = uploaded_images[0]
            logger.info(f"Processing image from URL for {query_type}: {image_url}")
            
            try:
                # Check if it's a base64 image or URL
                if image_url.startswith('data:image'):
                    # Already base64 encoded
                    image_base64 = image_url.split(',')[1] if ',' in image_url else image_url
                else:
                    # Download and encode
                    image_base64 = await self.download_and_encode_image(image_url)
                
                # Multi-modal message with image - enhanced for beauty analysis
                image_context = "Analyze this image for " + (
                    "facial features, skin tone, and beauty characteristics" if query_type in ["beauty", "integrated"] 
                    else "clothing try-on suitability"
                )
                
                messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"{image_context}. {query}"},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
                    ]
                })
                logger.info(f"Successfully added image to message for {query_type}")
                
            except Exception as e:
                logger.error(f"Failed to process image: {e}")
                # Fallback to text-only message
                messages.append({"role": "user", "content": query})
        else:
            # Text-only message
            messages.append({"role": "user", "content": query})
        
        return messages
    
    def _get_query_specific_context(self, query_type: str) -> str:
        """Get query-type specific context instructions"""
        if query_type == "beauty":
            return """
BEAUTY CONSULTATION MODE ACTIVE:
- Focus on beauty advice, makeup recommendations, and skincare guidance
- Use face analysis tools when images are provided
- Provide product recommendations based on Indian beauty market
- Consider skin tone, face shape, and climate factors
- Suggest application techniques and beauty routines
"""
        elif query_type == "fashion":
            return """
FASHION & CLOTHING MODE ACTIVE:
- Focus on clothing try-on, style advice, and fashion recommendations
- Use virtual try-on tools when appropriate
- Help with clothing selection and sizing
- Consider body type, style preferences, and occasion
- Assist with complete outfit coordination
"""
        elif query_type == "integrated":
            return """
INTEGRATED BEAUTY & FASHION MODE ACTIVE:
- Provide comprehensive beauty and fashion advice
- Coordinate makeup recommendations with clothing choices
- Consider overall style harmony between beauty and fashion
- Use both face analysis and virtual try-on tools as needed
- Create complete looks that combine makeup and outfits
"""
        else:
            return """
GENERAL ASSISTANCE MODE:
- Determine user's needs and route to appropriate services
- Offer both beauty consultation and fashion try-on options
- Provide helpful information about available features
"""
    
    async def _execute_enhanced_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        phone_number: str,
        query_type: str
    ) -> Any:
        """Execute MCP tool with enhanced beauty and fashion handling"""
        try:
            logger.info(f"Executing enhanced tool: {tool_name} for {query_type} with args: {arguments}")
            
            # Handle payment flow integration (same as original)
            if tool_name in ["create_payment_link_for_order", "place_order"]:
                return await self._handle_payment_flow(tool_name, arguments, phone_number)
            
            # Enhanced handling for beauty tools
            if tool_name in ["analyze_face_features", "beauty_consultation"]:
                return await self._handle_beauty_tool(tool_name, arguments, phone_number)
            
            # Enhanced handling for fashion tools
            if tool_name in ["virtual_tryon", "get_cloth_product"]:
                return await self._handle_fashion_tool(tool_name, arguments, phone_number)
            
            # Use server manager for tool execution
            if self.server_manager:
                result = await self.server_manager.call_tool(tool_name, arguments)
            else:
                # Fallback to legacy single server mode
                if not self.session:
                    raise RuntimeError("No MCP session available")
                result = await self.session.call_tool(tool_name, arguments)
            
            # Log the result
            logger.info(f"Enhanced tool {tool_name} executed successfully for {query_type}")
            
            # Update conversation history after tool execution
            await self._update_enhanced_conversation_history(
                phone_number, tool_name, arguments, result, query_type
            )
            
            # Extract content based on result type (same logic as original)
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
            logger.error(f"Enhanced tool execution failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": f"Enhanced tool execution failed: {str(e)}"
            }
    
    async def _handle_beauty_tool(self, tool_name: str, arguments: Dict[str, Any], phone_number: str) -> Any:
        """Enhanced handling for beauty-specific tools"""
        logger.info(f"Enhanced beauty tool handling: {tool_name}")
        
        # Add beauty-specific context to arguments if needed
        if tool_name == "beauty_consultation":
            # Enhance with session context
            session = await self.session_manager.get_session(phone_number)
            face_analysis = session.get('face_analysis', {})
            if face_analysis:
                arguments['context'] = {
                    'has_face_analysis': True,
                    'face_data': face_analysis.get('analysis', {})
                }
        
        # Execute through server manager
        if self.server_manager:
            return await self.server_manager.call_tool(tool_name, arguments)
        else:
            if not self.session:
                raise RuntimeError("No MCP session available")
            return await self.session.call_tool(tool_name, arguments)
    
    async def _handle_fashion_tool(self, tool_name: str, arguments: Dict[str, Any], phone_number: str) -> Any:
        """Enhanced handling for fashion-specific tools"""
        logger.info(f"Enhanced fashion tool handling: {tool_name}")
        
        # Add fashion-specific context to arguments if needed
        if tool_name == "virtual_tryon":
            # Ensure we have the user's phone number for S3 storage
            if 'user_phone' not in arguments:
                arguments['user_phone'] = phone_number
        
        # Execute through server manager
        if self.server_manager:
            return await self.server_manager.call_tool(tool_name, arguments)
        else:
            if not self.session:
                raise RuntimeError("No MCP session available")
            return await self.session.call_tool(tool_name, arguments)
    
    async def _get_enhanced_session_context(self, phone_number: str, uploaded_images: List[str], query_type: str) -> str:
        """Get enhanced session context with beauty and fashion data"""
        if not self.session_manager:
            # Fallback for cases where session manager isn't available
            return f"""
Enhanced Session State:
- Phone: {phone_number}
- Query Type: {query_type}
- Has uploaded image: {bool(uploaded_images)}
- Uploaded images: {uploaded_images or []}
"""
        
        try:
            # Get session from Redis
            session = await self.session_manager.get_session(phone_number)
            
            # Extract key information
            conversation_flow_state = session.get('conversation_flow_state', 'initial')
            browsing_state = session.get('browsing_state', {})
            tryon_state = session.get('tryon_state', {})
            order_state = session.get('order_state', {})
            user_details = session.get('user_details', {})
            
            # Enhanced beauty context
            beauty_consultations = session.get('beauty_consultations', [])
            face_analysis = session.get('face_analysis', {})
            
            # Build comprehensive enhanced context
            context_parts = [
                f"Enhanced Session State for {phone_number}:",
                f"- Query Type: {query_type}",
                f"- Conversation Flow: {conversation_flow_state}",
                f"- Has uploaded image: {bool(uploaded_images or tryon_state.get('user_image_uploaded'))}"
            ]
            
            if uploaded_images:
                context_parts.append(f"- Current uploaded images: {uploaded_images}")
            
            if tryon_state.get('user_image_url'):
                context_parts.append(f"- Session user image: {tryon_state['user_image_url']}")
            
            # Enhanced beauty context
            if beauty_consultations:
                context_parts.append(f"\nBeauty Consultation History:")
                context_parts.append(f"- Total consultations: {len(beauty_consultations)}")
                recent_consultations = beauty_consultations[-2:] if len(beauty_consultations) > 2 else beauty_consultations
                for i, consultation in enumerate(recent_consultations, 1):
                    query_preview = consultation.get('query', '')[:30]
                    context_parts.append(f"  {i}. {consultation.get('query_type', 'general')}: {query_preview}...")
            
            if face_analysis.get('analysis'):
                context_parts.append(f"\nFace Analysis Available:")
                analysis = face_analysis['analysis']
                context_parts.append(f"- Face shape: {analysis.get('face_shape', 'Unknown')}")
                context_parts.append(f"- Skin tone: {analysis.get('skin_tone', 'Unknown')}")
                context_parts.append(f"- Undertone: {analysis.get('undertone', 'Unknown')}")
            
            # Selected item context (fashion)
            selected_item = browsing_state.get('selected_item')
            if selected_item:
                context_parts.extend([
                    "\nSelected Fashion Item:",
                    f"- SKU: {selected_item.get('sku', 'Unknown')}",
                    f"- Name: {selected_item.get('name', 'Unknown')}",
                    f"- Category: {selected_item.get('category', 'Unknown')}",
                    f"- Price: ₹{selected_item.get('price', '0.00')}",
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
            if user_details.get('name'):
                context_parts.append(f"\nUser Details:")
                context_parts.append(f"- Name: {user_details['name']}")
            
            # Enhanced conversation history context
            history = session.get('conversation_history', [])
            if history:
                context_parts.append(f"\nConversation History:")
                context_parts.append(f"- Total messages: {len(history)}")
                # Add last few messages for context
                recent_messages = history[-3:] if len(history) > 3 else history
                for i, msg in enumerate(recent_messages, 1):
                    role = msg.get('role', 'unknown')
                    content_preview = msg.get('content', '')[:50]
                    context_parts.append(f"  {i}. {role}: {content_preview}...")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Failed to get enhanced session context: {e}")
            # Fallback context
            return f"""
Enhanced Session State:
- Phone: {phone_number}
- Query Type: {query_type}
- Has uploaded image: {bool(uploaded_images)}
- Uploaded images: {uploaded_images or []}
- Note: Enhanced session context retrieval failed
"""
    
    async def _update_enhanced_conversation_history(self, phone_number: str, tool_name: str, tool_args: Dict[str, Any], tool_result: Any, query_type: str):
        """Update conversation history with enhanced beauty and fashion context"""
        if not self.session_manager:
            return
        
        try:
            # Enhanced tool call summaries based on query type and tool
            enhanced_tools = {
                "get_cloth_product": lambda args: f"[Showed {query_type} clothing catalog - category: {args.get('category', 'all')}]",
                "virtual_tryon": lambda args: f"[Generated virtual try-on for {args.get('product_sku', 'selected item')}]",
                "place_order": lambda args: f"[Placed order for {len(args.get('items', []))} item(s)]",
                "beauty_consultation": lambda args: f"[Beauty consultation - query type: {tool_result.get('query_type', 'general')}]",
                "analyze_face_features": lambda args: f"[Analyzed facial features from uploaded image]",
                "get_beauty_products": lambda args: f"[Retrieved beauty products - category: {args.get('category', 'all')}]",
                "get_beauty_product_recommendations": lambda args: f"[Generated personalized beauty recommendations]",
                "store_face_analysis_result": lambda args: f"[Stored face analysis results]"
            }
            
            # Only add significant tool calls to conversation history for context
            if tool_name in enhanced_tools:
                summary = enhanced_tools[tool_name](tool_args)
                
                # Add to conversation history
                await self.session_manager.add_to_conversation_history(
                    phone_number, 
                    "assistant", 
                    summary
                )
                
                logger.info(f"Added enhanced tool call summary to conversation history", 
                           phone=phone_number, 
                           tool=tool_name,
                           query_type=query_type)
        
        except Exception as e:
            logger.error(f"Failed to update enhanced conversation history after tool call: {e}")
    
    # Include all the other methods from the original client
    # (download_and_encode_image, _handle_system_order_placement, _add_payment_completion_to_context, 
    #  _handle_payment_flow, _fix_schema_issues, cleanup, etc.)
    
    async def download_and_encode_image(self, image_url: str) -> str:
        """Download image from URL and convert to base64"""
        logger.info(f"Downloading image from: {image_url}")
        
        import base64
        import httpx
        
        try:
            # Check if it's a Twilio URL that needs authentication
            if 'api.twilio.com' in image_url:
                logger.info("Detected Twilio URL, using authenticated download")
                
                # Get Twilio credentials
                account_sid = os.getenv('TWILIO_ACCOUNT_SID')
                auth_token = os.getenv('TWILIO_AUTH_TOKEN')
                
                if not account_sid or not auth_token:
                    raise Exception("Twilio credentials not found")
                
                # Download with authentication
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        image_url,
                        auth=(account_sid, auth_token),
                        timeout=30.0
                    )
                    response.raise_for_status()
                    image_data = response.content
            else:
                # Regular download
                async with httpx.AsyncClient() as client:
                    response = await client.get(image_url, timeout=30.0)
                    response.raise_for_status()
                    image_data = response.content
            
            # Encode to base64
            encoded = base64.b64encode(image_data).decode('utf-8')
            logger.info(f"Image encoded successfully, size: {len(encoded)} chars")
            return encoded
            
        except Exception as e:
            logger.error(f"Failed to download/encode image: {e}")
            raise
    
    def _fix_schema_issues(self, schema: Dict[str, Any], tool_name: str) -> Dict[str, Any]:
        """Fix common schema issues that cause OpenAI API errors"""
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
            order_result = await self._execute_enhanced_tool('place_order', place_order_args, phone_number, "order")
            
            if order_result.get('success'):
                order_id = order_result.get('order_id')
                payment_amount = payment_completed.get('amount', 0)
                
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
                # Use the original place_order tool from enhanced server
                tool_result = await self.server_manager.call_tool("place_order", arguments)
                
                # Extract the actual result from CallToolResult object
                if hasattr(tool_result, 'content'):
                    content = tool_result.content
                    if isinstance(content, list) and len(content) > 0:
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
    
    async def close(self):
        """Close Enhanced Beauty & Fashion MCP client"""
        await self.cleanup()
    
    async def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up Enhanced Beauty & Fashion MCP client...")
        
        # Clean up server manager
        if self.server_manager:
            try:
                await self.server_manager.cleanup()
            except Exception as e:
                logger.error("Error cleaning up enhanced server manager", error=str(e))
        
        # Clean up legacy exit stack
        try:
            await self.exit_stack.aclose()
        except Exception as e:
            logger.error("Error during enhanced cleanup", error=str(e))
        
        # Close Redis connection
        if self.redis_client:
            try:
                await self.redis_client.close()
            except Exception as e:
                logger.error("Error closing Redis connection", error=str(e))
        
        logger.info("Enhanced Beauty & Fashion cleanup complete")


# Enhanced usage example
async def main():
    """Example usage of the Enhanced Beauty & Fashion MCP Client"""
    client = BeautyFashionMCPClient()
    
    try:
        await client.initialize()
        logger.info("Enhanced Beauty & Fashion MCP Client initialized successfully")
        
        # Example beauty consultation
        beauty_response = await client.process_query(
            query="I need foundation recommendations for oily skin in humid climate",
            phone_number="+917XXXXXXXXX"
        )
        
        print("Beauty Response:", beauty_response)
        
        # Example fashion try-on
        fashion_response = await client.process_query(
            query="Show me casual t-shirts for virtual try-on",
            phone_number="+917XXXXXXXXX"
        )
        
        print("Fashion Response:", fashion_response)
        
        # Example integrated query
        integrated_response = await client.process_query(
            query="Help me create a complete look with makeup and outfit for a party",
            phone_number="+917XXXXXXXXX",
            uploaded_images=["https://example.com/user-photo.jpg"]
        )
        
        print("Integrated Response:", integrated_response)
        
    except Exception as e:
        logger.error(f"Error in main: {e}")
    finally:
        await client.cleanup()


if __name__ == "__main__":
    asyncio.run(main())