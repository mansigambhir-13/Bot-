import os
import json
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
from dotenv import load_dotenv
import uuid
import time

# Load environment variables
load_dotenv()

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import PlainTextResponse
from twilio.twiml.messaging_response import MessagingResponse
from twilio.request_validator import RequestValidator
import httpx
import redis.asyncio as redis
import structlog
from motor.motor_asyncio import AsyncIOMotorClient

from src.models import User, init_db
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
        self.twilio_validator: Optional[RequestValidator] = None
        self.connection_warmer: Optional[ConnectionWarmer] = None
        self.openai_manager: Optional[OpenAIManager] = None


deps = Dependencies()

app = FastAPI(title="Clothing Try-On WhatsApp Bot")


@app.on_event("startup")
async def startup_event():
    """Initialize connections and services"""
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
            logger.info("Connection warmer started")
        
        # Twilio Validator
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        if auth_token:
            deps.twilio_validator = RequestValidator(auth_token)
        
        # Initialize Message Service
        await MessageService.initialize()
        logger.info("Message service initialized")
        
        logger.info("All services initialized successfully")
        
    except Exception as e:
        logger.error("Startup error", error=str(e))
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup connections"""
    if deps.connection_warmer:
        await deps.connection_warmer.stop()
    if deps.mcp_pool:
        await deps.mcp_pool.close()
    if deps.redis_client:
        await deps.redis_client.close()
    if deps.mongo_client:
        deps.mongo_client.close()
    await MessageService.close()


@app.post("/twilio/whatsapp/webhook")
async def whatsapp_webhook(request: Request, background_tasks: BackgroundTasks):
    """Handle incoming WhatsApp messages via Twilio"""
    # Generate unique request ID
    request_id = f"req_{uuid.uuid4().hex[:12]}"
    
    try:
        # Get form data
        form_data = await request.form()
        
        # Extract phone number early for tracker
        from_number = form_data.get("From", "").replace("whatsapp:", "")
        
        # Create performance tracker
        tracker = create_tracker(request_id, from_number)
        
        async with tracker.async_time_stage(StageType.WEBHOOK_PROCESSING):
            # Validate Twilio signature (if in production)
            validation_start = time.time()
            if deps.twilio_validator and os.getenv("VALIDATE_TWILIO", "false").lower() == "true":
                signature = request.headers.get("X-Twilio-Signature", "")
                url = str(request.url)
                if not deps.twilio_validator.validate(url, form_data, signature):
                    raise HTTPException(status_code=403, detail="Invalid signature")
            tracker.stage_timings["webhook_processing"]["validation_time_seconds"] = round(time.time() - validation_start, 3)
        
            # Extract message details
            to_number = form_data.get("To", "").replace("whatsapp:", "")
            message_body = form_data.get("Body", "")
            message_sid = form_data.get("MessageSid", "")
            
            # Extract media if present
            num_media = int(form_data.get("NumMedia", 0))
            media_urls = []
            for i in range(num_media):
                media_url = form_data.get(f"MediaUrl{i}")
                if media_url:
                    media_urls.append(media_url)
            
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
                       media_count=num_media)
            
            # Process message in background
            background_tasks.add_task(
                process_message,
                from_number=from_number,
                message_body=message_body,
                media_urls=media_urls,
                message_sid=message_sid,
                request_id=request_id
            )
        
        # Return immediate response
        response = MessagingResponse()
        return PlainTextResponse(str(response), media_type="text/xml")
        
    except Exception as e:
        logger.error("Webhook error", error=str(e))
        response = MessagingResponse()
        response.message("Sorry, something went wrong. Please try again.")
        return PlainTextResponse(str(response), media_type="text/xml")


async def process_message(
    from_number: str,
    message_body: str,
    media_urls: list,
    message_sid: str,
    request_id: str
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
                        # Store image in S3 with public access
                        from src.services.image_service import ImageService
                        image_service = ImageService()
                        
                        # Upload user image to S3 with tracking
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
        
        # Check if this is a photo upload for virtual try-on
        # Send notification message BEFORE processing
        if uploaded_images and not message_body.strip():
            # This is likely a photo upload for virtual try-on
            # Check if user has a selected item in session
            session_data = await deps.session_manager.get_session(from_number)
            if session_data and session_data.get('browsing_state', {}).get('selected_item'):
                logger.info("Detected photo upload for try-on, sending notification", phone=from_number)
                await send_whatsapp_message(
                    from_number, 
                    "Processing your try-on... It will take up to 1 minute."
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
        if isinstance(response, dict):
            response_text = response.get("text", "I'll help you with that.")
            media_url = response.get("media_url")
        else:
            # Fallback for old string format
            response_text = str(response)
            media_url = None
        
        # Add conversation with personalization
        conv_start = time.time()
        await deps.session_manager.update_conversation_with_personalization(
            phone_number=from_number,
            user_message=message_body or f"[Uploaded image: {uploaded_images[0]}]" if uploaded_images else "",
            bot_response=response_text,
            metadata={
                "media_urls": uploaded_images,
                "message_sid": message_sid,
                "request_id": request_id
            }
        )
        tracker.track_session_operation("update_conversation_with_personalization", time.time() - conv_start)
        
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
    """Download media from Twilio URL"""
    try:
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        
        # Configure client to follow redirects
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=30.0
        ) as client:
            
            logger.info("Downloading media", url=url)
            
            response = await client.get(
                url,
                auth=(account_sid, auth_token)
            )
            
            logger.info("Media download response", 
                       status=response.status_code, 
                       content_type=response.headers.get("content-type"),
                       size=len(response.content))
            
            if response.status_code == 200:
                # Verify it's actually an image
                content_type = response.headers.get("content-type", "")
                if content_type.startswith("image/"):
                    logger.info("Successfully downloaded image", 
                               content_type=content_type,
                               size=len(response.content))
                    return response.content
                else:
                    logger.warning("Downloaded content is not an image", 
                                 content_type=content_type)
                    return None
            else:
                logger.error("Media download failed", 
                           url=url, 
                           status=response.status_code,
                           response_text=response.text[:200])
                return None
                
    except Exception as e:
        logger.error("Media download error", url=url, error=str(e))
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


async def send_product_catalog_messages(to_number: str, response_text: str):
    """Parse product catalog format and send multiple WhatsApp messages with images"""
    try:
        # Extract the catalog section
        start_marker = "PRODUCT_CATALOG_START"
        end_marker = "PRODUCT_CATALOG_END"
        
        start_idx = response_text.find(start_marker)
        end_idx = response_text.find(end_marker)
        
        if start_idx == -1 or end_idx == -1:
            logger.warning("Product catalog markers not found, sending as regular message")
            await send_whatsapp_message(to_number, response_text)
            return
        
        # Extract catalog content
        catalog_content = response_text[start_idx + len(start_marker):end_idx].strip()
        
        # Send intro message if there's text before the catalog
        intro_text = response_text[:start_idx].strip()
        if intro_text:
            await send_whatsapp_message(to_number, intro_text)
            await asyncio.sleep(1)  # Small delay between messages
        
        # Parse and send each product
        lines = catalog_content.split('\n')
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
                
            # Parse format: [Product Name]|[Price]|[Image URL]
            parts = line.split('|')
            if len(parts) >= 3:
                product_name = parts[0].strip()
                price = parts[1].strip()
                image_url = parts[2].strip()
                
                # Create product message
                product_message = f"{line_num}. {product_name}\n- Price: {price}"
                
                # Send with image
                logger.info(f"Sending product {line_num}: {product_name} with image")
                await send_whatsapp_message(to_number, product_message, image_url)
                await asyncio.sleep(1)  # Small delay between messages
            else:
                logger.warning(f"Invalid product line format: {line}")
        
        # Send outro message if there's text after the catalog
        outro_text = response_text[end_idx + len(end_marker):].strip()
        if outro_text:
            await asyncio.sleep(1)
            await send_whatsapp_message(to_number, outro_text)
            
        logger.info(f"Sent product catalog with {len([l for l in lines if l.strip()])} products")
        
    except Exception as e:
        logger.error(f"Error sending product catalog: {e}")
        # Fallback to regular message
        await send_whatsapp_message(to_number, response_text)


async def send_whatsapp_message(to_number: str, message: str, media_url: Optional[str] = None, tracker: Optional[PerformanceTracker] = None):
    """Send WhatsApp message via Twilio with optional media"""
    send_start = time.time()
    try:
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        from_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
        
        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
        
        data = {
            "From": f"whatsapp:{from_number}",
            "To": f"whatsapp:{to_number}",
            "Body": message
        }
        
        # Add media URL if provided
        if media_url:
            # Check if we need to generate presigned URL for E2E
            if "objectstore.e2enetworks.net" in media_url and "?" not in media_url:
                # This is an E2E URL without query params, might need presigned URL
                logger.info("Detected E2E URL, checking if presigned URL needed", url=media_url)
                
                # Quick check if URL is publicly accessible
                import httpx as httpx_check
                try:
                    async with httpx_check.AsyncClient() as check_client:
                        check_response = await check_client.head(media_url, timeout=5.0)
                        logger.info(f"E2E URL accessibility check: {check_response.status_code}", url=media_url)
                        if check_response.status_code == 403:
                            # Need presigned URL
                            logger.info("E2E URL not public, generating presigned URL")
                            from src.services.e2e_image_service import E2EImageService
                            e2e_service = E2EImageService()
                            
                            # Extract bucket name and key from URL
                            # URL format: https://objectstore.e2enetworks.net/bucket-name/path/to/file.jpg
                            url_parts = media_url.replace("https://objectstore.e2enetworks.net/", "").split("/", 1)
                            if len(url_parts) == 2:
                                actual_bucket = url_parts[0]
                                key = url_parts[1]
                                logger.info(f"Extracted bucket: {actual_bucket}, key: {key}")
                            else:
                                # Fallback to old method
                                bucket_name = os.getenv("E2E_BUCKET_NAME", "cloths-data")
                                key = media_url.split(f"{bucket_name}/")[-1]
                            
                            # Generate presigned URL
                            media_url = await e2e_service.generate_presigned_url(key, expires_in=3600)
                            logger.info("Using presigned URL for WhatsApp", url=media_url[:80] + "...")
                except Exception as e:
                    logger.warning("Could not check E2E URL accessibility", error=str(e))
            
            data["MediaUrl"] = media_url
            logger.info("Sending message with media", to=to_number, media_url=media_url)
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                data=data,
                auth=(account_sid, auth_token)
            )
            
            send_time_ms = (time.time() - send_start) * 1000
            
            if response.status_code != 201:
                logger.error("Failed to send WhatsApp message",
                           status=response.status_code,
                           response=response.text)
            else:
                logger.info("WhatsApp message sent", to=to_number, has_media=bool(media_url))
                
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