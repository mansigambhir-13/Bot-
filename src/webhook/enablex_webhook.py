import os
import json
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
from dotenv import load_dotenv
import uuid
import time
import base64
import warnings

# Suppress the specific transformers warning
warnings.filterwarnings("ignore", message=".*encoder_attention_mask.*", category=FutureWarning)

# Load environment variables
load_dotenv()

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import httpx
import redis.asyncio as redis
import structlog
from motor.motor_asyncio import AsyncIOMotorClient

from src.models import init_db
from src.mcp.mcp_client_pool import MCPClientPool
from src.core.session_manager import SessionManager
from src.core.performance_logger import (
    PerformanceTracker, 
    create_tracker, 
    remove_tracker,
    StageType,
    track_operation,
    async_track_operation
)
from src.core.connection_warmer import get_connection_warmer
from src.core.openai_manager import get_openai_manager
from src.services.message_service import MessageService


logger = structlog.get_logger()


class Dependencies:
    def __init__(self):
        self.mongo_client: Optional[AsyncIOMotorClient] = None
        self.redis_client: Optional[redis.Redis] = None
        self.mcp_pool: Optional[MCPClientPool] = None
        self.session_manager: Optional[SessionManager] = None
        self.connection_warmer: Optional[ConnectionWarmer] = None
        self.openai_manager: Optional[OpenAIManager] = None


deps = Dependencies()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle"""
    # Startup
    try:
        # MongoDB
        mongo_uri = os.getenv("MONGODB_URI")
        if not mongo_uri:
            raise ValueError("MONGODB_URI environment variable is required")
        db_name = os.getenv("DB_NAME", "clothing_bot")
        deps.mongo_client = await init_db(mongo_uri, db_name)
        logger.info("MongoDB connected")
        
        # Redis
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        deps.redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}")
        logger.info("Redis connected")
        
        # Session Manager
        deps.session_manager = SessionManager(deps.redis_client)
        
        # Initialize OpenAI Manager (shared client)
        if os.getenv("USE_SHARED_OPENAI_CLIENT", "true").lower() == "true":
            deps.openai_manager = get_openai_manager()
            await deps.openai_manager.warm_clients()
            logger.info("OpenAI manager initialized with warmed clients")
        
        # MCP Client Pool
        deps.mcp_pool = MCPClientPool(max_connections=5)
        await deps.mcp_pool.initialize()
        logger.info("MCP client pool initialized")
        
        # Connection Warmer
        if os.getenv("ENABLE_CONNECTION_WARMING", "true").lower() == "true":
            deps.connection_warmer = await get_connection_warmer(mcp_pool=deps.mcp_pool)
            await deps.connection_warmer.start()
            warm_count = int(os.getenv("WARM_CONNECTION_COUNT", "2"))
            keep_alive = int(os.getenv("KEEP_ALIVE_INTERVAL", "30"))
            logger.info(f"Connection warmer started - Pre-warming {warm_count} connections, keep-alive every {keep_alive}s")
        
        # Initialize Message Service
        await MessageService.initialize()
        logger.info("Message service initialized")
        
        logger.info("All services initialized successfully")
        
    except Exception as e:
        logger.error("Startup error", error=str(e))
        raise
    
    # Yield control to the application
    yield
    
    # Shutdown
    logger.info("Shutting down services...")
    
    # Log cache statistics
    from src.memory.mem0_manager import mem0_manager
    if hasattr(mem0_manager, '_cache_hits'):
        logger.info(f"Embedding cache statistics - Hits: {mem0_manager._cache_hits}, Misses: {mem0_manager._cache_misses}, "
                   f"Hit rate: {mem0_manager._cache_hits / (mem0_manager._cache_hits + mem0_manager._cache_misses) * 100:.1f}%" 
                   if (mem0_manager._cache_hits + mem0_manager._cache_misses) > 0 else "No cache usage")
    
    if deps.connection_warmer:
        await deps.connection_warmer.stop()
    if deps.mcp_pool:
        await deps.mcp_pool.close()
    if deps.redis_client:
        await deps.redis_client.aclose()
    if deps.mongo_client:
        deps.mongo_client.close()
    await MessageService.close()


app = FastAPI(title="Clothing Try-On WhatsApp Bot - EnableX", lifespan=lifespan)


@app.post("/enablex/whatsapp/webhook")
async def whatsapp_webhook(request: Request, background_tasks: BackgroundTasks):
    """Handle incoming WhatsApp messages via EnableX"""
    # Generate unique request ID
    request_id = f"req_{uuid.uuid4().hex[:12]}"
    
    try:
        # Get JSON data (EnableX uses JSON, not form data)
        body = await request.json()
        
        # Check if this is an incoming message
        if "messages" in body and body["messages"]:
            # Handle incoming messages
            for message in body["messages"]:
                from_number = message.get("from", "")
                message_type = message.get("type", "")
                message_id = message.get("id", "")
                
                # Create performance tracker
                tracker = create_tracker(request_id, from_number)
                
                async with tracker.async_time_stage(StageType.WEBHOOK_PROCESSING):
                    # Extract message content based on type
                    message_body = ""
                    media_urls = []
                    
                    if message_type == "text":
                        message_body = message.get("text", {}).get("body", "")
                    elif message_type == "image":
                        image_data = message.get("image", {})
                        media_urls.append(image_data.get("fileLink", ""))
                        message_body = image_data.get("caption", "")
                    elif message_type == "document":
                        doc_data = message.get("document", {})
                        media_urls.append(doc_data.get("fileLink", ""))
                        message_body = doc_data.get("caption", "")
                    elif message_type == "video":
                        video_data = message.get("video", {})
                        media_urls.append(video_data.get("fileLink", ""))
                        message_body = video_data.get("caption", "")
                    
                    # Set request metadata in tracker
                    tracker.set_request_metadata(
                        message_content=message_body,
                        has_media=bool(media_urls),
                        media_count=len(media_urls)
                    )
                    
                    logger.info("Received WhatsApp message",
                               request_id=request_id,
                               from_number=from_number,
                               message=message_body,
                               media_count=len(media_urls))
                
                # Process message in background
                background_tasks.add_task(
                    process_message,
                    from_number=from_number,
                    message_body=message_body,
                    media_urls=media_urls,
                    message_sid=message_id,
                    request_id=request_id,
                    background_tasks=background_tasks
                )
        
        elif "statuses" in body and body["statuses"]:
            # Handle status updates (sent, delivered, read, failed)
            for status in body["statuses"]:
                status_type = status.get("status", "")
                message_id = status.get("id", "")
                recipient = status.get("recipient_id", "")
                logger.info(f"Status update: {status_type} for message {message_id} to {recipient}")
        
        # Return success response
        return JSONResponse({"status": "success", "message": "Webhook processed"})
        
    except Exception as e:
        logger.error("Webhook error", error=str(e))
        return JSONResponse({"status": "error", "message": str(e)})


async def process_message(
    from_number: str,
    message_body: str,
    media_urls: list,
    message_sid: str,
    request_id: str,
    background_tasks: BackgroundTasks = None
):
    """Process message asynchronously"""
    # Get the tracker created in webhook
    tracker = create_tracker(request_id, from_number) if not request_id else None
    if not tracker:
        from src.core.performance_logger import get_tracker
        tracker = get_tracker(request_id)
    
    if not tracker:
        logger.error("No performance tracker found", request_id=request_id)
        tracker = create_tracker(request_id, from_number)
    
    try:
        # Initialize user session with database data
        from src.services.user_initialization_service import UserInitializationService
        user_init_service = UserInitializationService(deps.session_manager)
        
        # Get or create user and load session with performance tracking
        async with tracker.async_time_stage(StageType.SESSION_OPERATIONS):
            session_start = time.time()
            session = await user_init_service.initialize_user_session(from_number)
            tracker.track_session_operation("initialize_user_session", time.time() - session_start)
        
        # Normalize phone number for message storage
        normalized_phone = MessageService.normalize_phone_number(from_number)
        
        # Handle media uploads
        uploaded_images = []
        if media_urls:
            logger.info("Processing media uploads", request_id=request_id, count=len(media_urls))
            
            for idx, url in enumerate(media_urls):
                logger.info(f"Processing media {idx+1}/{len(media_urls)}", request_id=request_id, url=url)
                
                # Download and validate image with tracking
                download_start = time.time()
                image_data = await download_media(url)
                download_time_seconds = time.time() - download_start
                
                if image_data:
                    tracker.track_media_operation(
                        url=url,
                        operation_type="download",
                        size_bytes=len(image_data),
                        success=True
                    )
                    tracker.stage_timings["webhook_processing"]["media_downloads"].append({
                        "url": url[:100] + "..." if len(url) > 100 else url,
                        "download_time_seconds": round(download_time_seconds, 3),
                        "size_bytes": len(image_data)
                    })
                    
                    try:
                        # Store image in Azure with public access
                        from src.services.image_service import ImageService
                        image_service = ImageService()
                        
                        # Upload user image to Azure with tracking
                        upload_start = time.time()
                        image_url = await image_service.upload_user_image(from_number, image_data)
                        upload_time_seconds = time.time() - upload_start
                        
                        uploaded_images.append(image_url)
                        
                        tracker.track_media_operation(
                            url=image_url,
                            operation_type="upload",
                            size_bytes=len(image_data),
                            success=True
                        )
                        
                        # Update the media download entry with upload time
                        if tracker.stage_timings["webhook_processing"]["media_downloads"]:
                            tracker.stage_timings["webhook_processing"]["media_downloads"][-1]["upload_to_azure_time_seconds"] = round(upload_time_seconds, 3)
                        
                        logger.info("User image uploaded to Azure", 
                                   request_id=request_id,
                                   phone=from_number,
                                   url=image_url,
                                   size=len(image_data))
                    
                    except Exception as upload_error:
                        tracker.track_media_operation(
                            url=url,
                            operation_type="upload",
                            success=False,
                            error=str(upload_error)
                        )
                        logger.error("Failed to upload image to Azure", 
                                   request_id=request_id,
                                   phone=from_number,
                                   error=str(upload_error))
                else:
                    tracker.track_media_operation(
                        url=url,
                        operation_type="download",
                        success=False,
                        error="Download failed"
                    )
                    logger.warning("Failed to download media", request_id=request_id, url=url)
        
        # Check context for photo upload
        # Send notification message BEFORE processing based on active service
        if uploaded_images and not message_body.strip():
            # Get session to check active service
            session_data = await deps.session_manager.get_session(from_number)
            active_services = session_data.get('user_data', {}).get('user_active_services', ['fashion'])
            
            # Log active services for debugging
            logger.info("Active services in session", 
                       request_id=request_id,
                       phone=from_number,
                       active_services=active_services)
            
            # Check if beauty service is active
            if 'beauty' in active_services:
                # Check if in beauty consultation context
                beauty_state = session_data.get('beauty', {}).get('service_state', '')
                conversation_history = session_data.get('conversation_data', {}).get('history', [])
                
                # Check if recent conversation mentions beauty/skincare/makeup
                recent_beauty_context = False
                if conversation_history:
                    # Check last 3 messages for beauty context
                    for msg in conversation_history[-3:]:
                        if any(word in msg.get('content', '').lower() for word in ['skin', 'beauty', 'makeup', 'face', 'skincare', 'foundation', 'analyze']):
                            recent_beauty_context = True
                            break
                
                if beauty_state in ['consultation_started', 'awaiting_face_image'] or recent_beauty_context:
                    logger.info("Detected photo upload for beauty analysis", phone=from_number)
                    await send_whatsapp_message(
                        from_number, 
                        "Analyzing your face for personalized beauty recommendations...",
                        tracker=tracker
                    )
                    # Small delay to ensure message is sent before processing
                    await asyncio.sleep(0.5)
            # Check for fashion try-on
            elif session_data.get('browsing_state', {}).get('selected_item'):
                logger.info("Detected photo upload for try-on, sending notification", phone=from_number)
                await send_whatsapp_message(
                    from_number, 
                    "Processing your try-on... It will take up to 1 minute.",
                    tracker=tracker
                )
                # Small delay to ensure message is sent before processing
                await asyncio.sleep(0.5)

        # Add uploaded images to conversation history only
        # Session updates will be handled by the MCP server tools
        if uploaded_images:
            # Add to conversation history for context with tracking
            conv_start = time.time()
            await deps.session_manager.add_to_conversation_history(
                from_number, 
                "user", 
                f"[Uploaded image: {uploaded_images[0]}]"
            )
            tracker.track_session_operation("add_image_to_history", time.time() - conv_start)
            
            logger.info("Added uploaded image to conversation history", 
                       request_id=request_id,
                       phone=from_number,
                       image_count=len(uploaded_images))
        
        # Add text message to conversation history if present
        if message_body.strip():
            conv_start = time.time()
            await deps.session_manager.add_to_conversation_history(
                from_number, 
                "user", 
                message_body
            )
            tracker.track_session_operation("add_text_to_history", time.time() - conv_start)
        
        # Store incoming message in database
        message_content = message_body.strip()
        media_link = uploaded_images[0] if uploaded_images else None
        
        if not message_content and uploaded_images:
            # Format message for image-only messages
            message_content = f"[Image(s) only - {len(uploaded_images)} file(s)]"
        elif message_content and uploaded_images:
            # Format message for text + images
            message_content = f"{message_content} [+{len(uploaded_images)} image(s)]"
        elif not message_content:
            # Empty message
            message_content = "[Empty message]"
        
        # Store the incoming message
        await MessageService.store_message(
            user_id=normalized_phone,
            content=message_content,
            is_inbound=True,
            media_link=media_link
        )
        
        # Log active services before processing
        session_before = await deps.session_manager.get_session(from_number)
        active_services_before = session_before.get('user_data', {}).get('user_active_services', ['fashion'])
        logger.info("Active services before MCP processing", 
                   request_id=request_id,
                   phone=from_number,
                   active_services=active_services_before)
        
        # Process with MCP client
        mcp_start = time.time()
        async with deps.mcp_pool.get_connection(from_number) as client:
            # Track connection acquisition
            connection_time_seconds = time.time() - mcp_start
            
            # Set connection info in tracker from client metadata
            connection_id = getattr(client, '_connection_id', f"conn_{from_number[:8]}")
            was_reused = getattr(client, '_was_reused', False)
            acquisition_time_seconds = getattr(client, '_acquisition_time_seconds', connection_time_seconds)
            
            tracker.set_mcp_connection_info(
                connection_id=connection_id,
                was_reused=was_reused,
                acquisition_time_seconds=acquisition_time_seconds
            )
            
            # Process query with tracker
            response = await client.process_query(
                query=message_body,
                phone_number=from_number,
                uploaded_images=uploaded_images,
                request_id=request_id
            )
        
        # Extract text and media URL from response
        logger.debug(f"MCP response type: {type(response)}, content: {response}")
        
        if isinstance(response, dict):
            response_text = response.get("text", "I'll help you with that.")
            media_url = response.get("media_url")
            logger.debug(f"Extracted text: {response_text}, media_url: {media_url}")
        else:
            # Fallback for old string format
            response_text = str(response)
            media_url = None
            logger.debug(f"Using string response: {response_text}")
        
        # Log active services after processing
        session_after = await deps.session_manager.get_session(from_number)
        active_services_after = session_after.get('user_data', {}).get('user_active_services', ['fashion'])
        logger.info("Active services after MCP processing", 
                   request_id=request_id,
                   phone=from_number,
                   active_services=active_services_after)
        
        # Add conversation with personalization asynchronously
        # This saves ~4.8 seconds by not waiting for embedding generation
        logger.info("Scheduling async personalization update")
        background_tasks.add_task(
            deps.session_manager.update_conversation_with_personalization,
            from_number,
            message_body or f"[Uploaded image: {uploaded_images[0]}]" if uploaded_images else "",
            response_text,
            {
                "media_urls": uploaded_images,
                "platform": "enablex",
                "message_id": message_sid,
                "request_id": request_id
            }
        )
        # Track that we scheduled it (instant)
        tracker.track_session_operation("update_conversation_with_personalization_scheduled", 0.001)
        
        # Handle product interactions for personalization
        if os.getenv("PERSONALIZATION_ENABLED", "true").lower() == "true":
            # Check if response contains product information
            if isinstance(response, dict) and "product_info" in response:
                from src.services.personalization_service import PersonalizationService
                personalization_service = PersonalizationService(deps.session_manager)
                
                await personalization_service.handle_product_interaction(
                    phone_number=from_number,
                    product_info=response["product_info"],
                    interaction_type=response.get("interaction_type", "view"),
                    user_message=message_body
                )
        
        # Store outgoing bot response in database
        await MessageService.store_message(
            user_id=normalized_phone,
            content=response_text,
            is_inbound=False,
            media_link=media_url
        )
        
        # Track response delivery stage
        async with tracker.async_time_stage(StageType.RESPONSE_DELIVERY):
            # Track formatting time
            format_start = time.time()
            
            # Check if response contains product listings with images
            products = parse_product_listings(response_text)
            
            tracker.stage_timings["response_delivery"]["formatting_time_seconds"] = round(time.time() - format_start, 3)
            
            if products:
                logger.info(f"Detected {len(products)} products in response", request_id=request_id)
                
                # Send intro message if present
                intro_text = extract_intro_text(response_text)
                if intro_text:
                    await send_whatsapp_message(from_number, intro_text, tracker=tracker)
                    await asyncio.sleep(1)
                
                # Send each product as a separate message with image + description
                for i, product in enumerate(products, 1):
                    product_message = f"{i}. {product['name']}\n{product['description']}"
                    logger.info(f"Sending product {i}: {product['name']} with image", request_id=request_id)
                    await send_whatsapp_message(from_number, product_message, product['image_url'], tracker=tracker)
                    await asyncio.sleep(1)  # Small delay between messages
            elif media_url:
                logger.info(f"Sending WhatsApp message with media: {media_url}", request_id=request_id)
                await send_whatsapp_message(from_number, response_text, media_url, tracker=tracker)
            else:
                await send_whatsapp_message(from_number, response_text, tracker=tracker)
        
        # Log final performance metrics
        tracker.log_performance()
        
    except Exception as e:
        logger.error("Message processing error", 
                    request_id=request_id,
                    phone=from_number, 
                    error=str(e))
        await send_whatsapp_message(
            from_number,
            "Sorry, I couldn't process your message. Please try again.",
            tracker=tracker
        )
        
        # Log performance even on error
        if tracker:
            tracker.log_performance()
    
    finally:
        # Clean up tracker
        if request_id:
            remove_tracker(request_id)


async def download_media(url: str) -> Optional[bytes]:
    """Download media from EnableX URL using get-media API"""
    try:
        # Get app credentials for Basic Auth
        app_id = os.getenv("ENABLEX_APP_ID")
        app_key = os.getenv("ENABLEX_APP_KEY")
        
        if not app_id or not app_key:
            logger.error("ENABLEX_APP_ID or ENABLEX_APP_KEY not configured")
            return None
        
        # Create Basic auth header
        auth_string = f"{app_id}:{app_key}"
        auth_bytes = auth_string.encode('utf-8')
        auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
        
        # Configure client
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=30.0
        ) as client:
            
            logger.info("Downloading media using get-media API with Basic Auth", fileLink=url)
            
            # Call EnableX get-media API with Basic Auth
            response = await client.request(
                method="GET",
                url="https://api.enablex.io/whatsapp/v1/get-media",
                json={"fileLink": url},
                headers={
                    "Authorization": f"Basic {auth_b64}",
                    "Content-Type": "application/json"
                }
            )
            
            logger.info("Get-media API response", 
                       status=response.status_code, 
                       content_type=response.headers.get("content-type"))
            
            if response.status_code == 200:
                # Check if response is direct binary image data
                content_type = response.headers.get("content-type", "")
                
                if content_type.startswith("image/"):
                    # Direct image binary response
                    logger.info("Received direct image binary", 
                               content_type=content_type,
                               size=len(response.content))
                    return response.content
                    
                elif content_type.startswith("application/json"):
                    # JSON response - could contain base64 data or URL
                    try:
                        data = response.json()
                        
                        # Check for base64 encoded image
                        if "data" in data and data["data"].startswith("data:image"):
                            # Extract base64 data
                            base64_data = data["data"].split(",")[1]
                            image_bytes = base64.b64decode(base64_data)
                            logger.info("Decoded base64 image", size=len(image_bytes))
                            return image_bytes
                            
                        # Check for media URL in response
                        elif "url" in data:
                            # Download from provided URL
                            media_url = data["url"]
                            logger.info("Got media URL from API, downloading", url=media_url)
                            
                            media_response = await client.get(media_url)
                            if media_response.status_code == 200:
                                logger.info("Downloaded image from media URL", 
                                           size=len(media_response.content))
                                return media_response.content
                            else:
                                logger.error("Failed to download from media URL",
                                           status=media_response.status_code)
                                return None
                        
                        else:
                            logger.error("Unexpected JSON response format", data=data)
                            return None
                            
                    except Exception as json_error:
                        logger.error("Failed to parse JSON response", error=str(json_error))
                        return None
                        
                else:
                    logger.warning("Unexpected content type", content_type=content_type)
                    return None
                    
            else:
                error_text = response.text[:500] if response.text else "No error text"
                logger.error("Get-media API failed", 
                           fileLink=url, 
                           status=response.status_code,
                           error=error_text)
                return None
                
    except Exception as e:
        logger.error("Media download error", fileLink=url, error=str(e))
        return None


def parse_product_listings(text: str) -> List[Dict[str, str]]:
    """Parse product listings from text and extract individual products with their details"""
    import re
    
    products = []
    
    # Split text into lines and look for numbered product entries
    lines = text.split('\n')
    current_product = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Check if line starts with a number (product entry)
        if re.match(r'^\d+\.\s+', line):
            # Save previous product if exists
            if current_product and current_product.get('image_url'):
                products.append(current_product)
            
            # Start new product
            product_name = re.sub(r'^\d+\.\s+', '', line).strip()
            current_product = {
                'name': product_name,
                'description': '',
                'image_url': ''
            }
        elif current_product:
            # Check for image markdown
            img_match = re.search(r'!\[([^\]]*)\]\(([^\)]+)\)', line)
            if img_match and img_match.group(2).startswith('http'):
                current_product['image_url'] = img_match.group(2)
            else:
                # Add to description if it's not an image line
                if line.startswith('- '):
                    if current_product['description']:
                        current_product['description'] += '\n' + line
                    else:
                        current_product['description'] = line
    
    # Don't forget the last product
    if current_product and current_product.get('image_url'):
        products.append(current_product)
    
    logger.info(f"Parsed {len(products)} products from text")
    return products


def extract_intro_text(text: str) -> str:
    """Extract intro text before the first numbered product"""
    import re
    
    # Find the first numbered product
    match = re.search(r'^\d+\.\s+', text, re.MULTILINE)
    if match:
        intro = text[:match.start()].strip()
        return intro if intro else None
    
    return None


async def send_whatsapp_message(to_number: str, message: str, media_url: Optional[str] = None, tracker: Optional[PerformanceTracker] = None):
    """Send WhatsApp message via EnableX with optional media"""
    send_start = time.time()
    try:
        app_id = os.getenv("ENABLEX_APP_ID")
        app_key = os.getenv("ENABLEX_APP_KEY")
        from_number = os.getenv("ENABLEX_WHATSAPP_NUMBER")
        
        url = "https://api.enablex.io/whatsapp/v1/messages"
        
        # Create auth header
        auth_string = f"{app_id}:{app_key}"
        auth_bytes = auth_string.encode('utf-8')
        auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
        
        headers = {
            "Authorization": f"Basic {auth_b64}",
            "Content-Type": "application/json"
        }
        
        # Build payload based on message type
        payload = {
            "to": to_number,
            "from": from_number,
            "type": "text",
            "text": {
                "body": message
            }
        }
        
        logger.debug(f"Sending WhatsApp message payload: {payload}")
        
        # Add media URL if provided
        if media_url:
            # Update payload for image message
            payload["type"] = "image"
            del payload["text"]
            payload["image"] = {
                "link": media_url,
                "caption": message
            }
            logger.info("Sending message with media", to=to_number, media_url=media_url)
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers
            )
            
            send_time_ms = (time.time() - send_start) * 1000
            
            if response.status_code not in [200, 201]:
                logger.error("Failed to send WhatsApp message",
                           status=response.status_code,
                           response=response.text)
            else:
                # Log the full response for debugging
                logger.info("WhatsApp message sent", 
                          to=to_number, 
                          has_media=bool(media_url),
                          status_code=response.status_code,
                          response_body=response.text[:200] if response.text else "No response body")
                
                # Track successful send
                if tracker:
                    message_type = "media" if media_url else "text"
                    message_size = len(message.encode()) + (len(media_url.encode()) if media_url else 0)
                    tracker.track_whatsapp_send(
                        message_type=message_type,
                        size_bytes=message_size,
                        send_time_seconds=send_time_ms / 1000,  # Convert to seconds
                        media_url=media_url
                    )
                
    except Exception as e:
        logger.error("WhatsApp send error", to=to_number, error=str(e))


@app.post("/webhook/order-confirmation")
async def handle_order_confirmation(request: Request, background_tasks: BackgroundTasks):
    """Handle order confirmation details from payment completion"""
    try:
        # Parse the order confirmation payload
        payload = await request.json()
        
        phone_number = payload.get("phone_number")
        payment_id = payload.get("payment_id")
        amount = payload.get("amount")
        order_details = payload.get("order_details", {})
        
        if not phone_number:
            raise HTTPException(status_code=400, detail="phone_number is required")
        
        logger.info(f"Received order confirmation for {phone_number}", 
                   payment_id=payment_id, amount=amount)
        
        # Process order confirmation in background
        background_tasks.add_task(
            process_order_confirmation,
            phone_number,
            payment_id,
            amount,
            order_details
        )
        
        return {"status": "success", "message": "Order confirmation received"}
        
    except Exception as e:
        logger.error(f"Error handling order confirmation: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


async def process_order_confirmation(
    phone_number: str,
    payment_id: str,
    amount: float,
    order_details: Dict[str, Any]
) -> None:
    """Process order confirmation and place order via MCP client"""
    try:
        logger.info(f"Processing order confirmation for {phone_number}")
        
        # Get MCP client from pool
        async with deps.mcp_pool.get_connection(phone_number) as mcp_client:
            # Update session with payment completion info
            session = await deps.session_manager.get_session(phone_number)
            
            # Mark payment as completed
            session["payment_completed"] = {
                "payment_id": payment_id,
                "amount": amount,
                "method": order_details.get("payment_method", "unknown"),
                "completed_at": datetime.now().isoformat(),
                "status": "completed",
                "ready_for_order_placement": True,
                "order_details": order_details
            }
            
            # Also update payment_state for consistency
            session["payment_state"] = {
                "status": "completed",
                "payment_id": payment_id,
                "amount": amount,
                "completed_at": datetime.now().isoformat()
            }
            
            # Mark conversation flow
            session["conversation_flow_state"] = "payment_webhook_received"
            
            # Update session
            await deps.session_manager.update_session(phone_number, session)
            
            # Get order state from session
            order_state = session.get('order_state', {})
            selected_items = order_state.get('selected_items', [])
            
            if not selected_items:
                logger.error(f"No selected items found for {phone_number}")
                await send_whatsapp_message(
                    phone_number,
                    "⚠️ Payment received but no order items found. Please contact support."
                )
                return
            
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
            
            # Call place_order via MCP client
            logger.info(f"Placing order via MCP client for {phone_number}")
            
            # Create a simple query that will trigger order placement
            order_query = f"SYSTEM_ORDER_PLACEMENT: Payment of ₹{amount} confirmed (ID: {payment_id}). Place order now."
            
            result = await mcp_client.process_query(
                query=order_query,
                phone_number=phone_number
            )
            
            if result and result.get('text'):
                # Send order confirmation to user
                await send_whatsapp_message(
                    phone_number,
                    result['text']
                )
                logger.info(f"Order placed successfully for {phone_number}")
            else:
                # Fallback: manual order placement
                logger.warning(f"MCP client didn't return order confirmation, trying direct tool call")
                
                # Try direct tool execution (if available)
                order_result = await mcp_client._execute_tool('place_order', place_order_args, phone_number)
                
                if order_result.get('success'):
                    order_id = order_result.get('order_id')
                    confirmation_msg = f"🎉 Order Confirmed!\n\nYour order #{order_id} has been successfully placed!\n\nPayment: ₹{amount}\nDelivery: 3-5 business days\n\nThank you for your purchase! 🛍️"
                    
                    await send_whatsapp_message(phone_number, confirmation_msg)
                    logger.info(f"Order {order_id} placed successfully for {phone_number}")
                else:
                    logger.error(f"Failed to place order for {phone_number}: {order_result}")
                    await send_whatsapp_message(
                        phone_number,
                        "⚠️ Payment received but order placement failed. Our team will contact you shortly."
                    )
            
    except Exception as e:
        logger.error(f"Error processing order confirmation for {phone_number}: {e}", exc_info=True)
        
        # Send error notification to user
        try:
            await send_whatsapp_message(
                phone_number,
                "⚠️ We received your payment but encountered an issue processing your order. Our team will contact you shortly to resolve this."
            )
        except Exception as send_error:
            logger.error(f"Failed to send error notification: {send_error}")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    health_data = {
        "status": "healthy",
        "services": {
            "mongodb": deps.mongo_client is not None,
            "redis": deps.redis_client is not None,
            "mcp_pool": deps.mcp_pool is not None,
            "openai_manager": deps.openai_manager is not None,
            "connection_warmer": deps.connection_warmer is not None
        }
    }
    
    # Add pool statistics
    if deps.mcp_pool:
        health_data["mcp_pool_stats"] = deps.mcp_pool.get_stats()
    
    # Add warming statistics
    if deps.connection_warmer:
        health_data["warming_stats"] = deps.connection_warmer.get_stats()
    
    # Add OpenAI manager stats
    if deps.openai_manager:
        health_data["openai_stats"] = deps.openai_manager.get_stats()
    
    return health_data