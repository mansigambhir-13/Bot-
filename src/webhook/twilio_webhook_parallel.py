"""
Enhanced Twilio webhook with parallel message sending
"""
import asyncio
from typing import List, Dict, Any, Optional
import time
import httpx
import os
from src.core.performance_logger import PerformanceTracker
import structlog

logger = structlog.get_logger()


async def send_whatsapp_message_parallel(
    to_number: str, 
    message: str, 
    media_url: Optional[str] = None, 
    tracker: Optional[PerformanceTracker] = None
) -> Dict[str, Any]:
    """Send a single WhatsApp message and return result info"""
    send_start = time.time()
    
    logger.info(f"Attempting to send message", to=to_number, has_media=bool(media_url))
    
    try:
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        from_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
        
        # Log config values (without exposing sensitive data)
        logger.info("Twilio config check", 
                   has_sid=bool(account_sid), 
                   has_token=bool(auth_token), 
                   has_number=bool(from_number),
                   from_number_value=from_number if from_number else "None")
        
        # Clean up from_number if it has whatsapp: prefix
        if from_number and from_number.startswith("whatsapp:"):
            from_number = from_number.replace("whatsapp:", "")
            logger.info("Cleaned from_number", cleaned_value=from_number)
        
        if not all([account_sid, auth_token, from_number]):
            logger.error("Missing Twilio configuration")
            return {
                "success": False,
                "error": "Missing Twilio configuration",
                "time_seconds": time.time() - send_start,
                "message_type": "media" if media_url else "text"
            }
        
        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
        
        # Clean up to_number if it already has whatsapp: prefix
        if to_number.startswith("whatsapp:"):
            to_number = to_number.replace("whatsapp:", "")
        
        # Ensure to_number starts with +
        if not to_number.startswith("+"):
            logger.warning("to_number doesn't start with +, adding it", original=to_number)
            to_number = f"+{to_number}"
        
        data = {
            "From": f"whatsapp:{from_number}",
            "To": f"whatsapp:{to_number}",
            "Body": message
        }
        
        # Add media URL if provided
        if media_url:
            # Check if we need to generate presigned URL for E2E
            if "objectstore.e2enetworks.net" in media_url and "?" not in media_url:
                try:
                    async with httpx.AsyncClient() as check_client:
                        check_response = await check_client.head(media_url, timeout=5.0)
                        if check_response.status_code == 403:
                            # Need presigned URL
                            from src.services.e2e_image_service import E2EImageService
                            e2e_service = E2EImageService()
                            
                            # Extract bucket and key
                            url_parts = media_url.replace("https://objectstore.e2enetworks.net/", "").split("/", 1)
                            if len(url_parts) == 2:
                                key = url_parts[1]
                            else:
                                bucket_name = os.getenv("E2E_BUCKET_NAME", "cloths-data")
                                key = media_url.split(f"{bucket_name}/")[-1]
                            
                            media_url = await e2e_service.generate_presigned_url(key, expires_in=3600)
                except Exception as e:
                    logger.warning("Could not check E2E URL accessibility", error=str(e))
            
            data["MediaUrl"] = media_url
        
        # Log the request details (without auth)
        logger.info("Sending Twilio request", 
                   url=url,
                   to=data["To"],
                   from_=data["From"],
                   body_preview=message[:50] + "..." if len(message) > 50 else message,
                   has_media=bool(media_url))
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                data=data,
                auth=(account_sid, auth_token)
            )
            
            send_time_seconds = time.time() - send_start
            
            # Log response details
            logger.info("Twilio response", 
                       status_code=response.status_code,
                       send_time_seconds=send_time_seconds)
            
            result = {
                "success": response.status_code == 201,
                "status_code": response.status_code,
                "time_seconds": send_time_seconds,
                "message_type": "media" if media_url else "text",
                "media_url": media_url
            }
            
            if response.status_code != 201:
                result["error"] = response.text
                logger.error("Twilio API error", 
                           status_code=response.status_code,
                           error=response.text)
            
            # Track if tracker provided
            if tracker and result["success"]:
                message_size = len(message.encode()) + (len(media_url.encode()) if media_url else 0)
                tracker.track_whatsapp_send(
                    message_type=result["message_type"],
                    size_bytes=message_size,
                    send_time_seconds=send_time_seconds,
                    media_url=media_url
                )
            
            return result
            
    except Exception as e:
        logger.error("WhatsApp send error", to=to_number, error=str(e))
        return {
            "success": False,
            "error": str(e),
            "time_seconds": time.time() - send_start,
            "message_type": "media" if media_url else "text"
        }


async def send_messages_parallel(
    to_number: str,
    messages: List[Dict[str, Any]],
    tracker: Optional[PerformanceTracker] = None,
    batch_size: int = 3
) -> List[Dict[str, Any]]:
    """
    Send multiple messages in parallel with optional batching
    
    Args:
        to_number: Recipient phone number
        messages: List of message dicts with 'text' and optional 'media_url'
        tracker: Performance tracker
        batch_size: Max messages to send simultaneously (Twilio rate limit consideration)
    
    Returns:
        List of results for each message
    """
    all_results = []
    
    # Process messages in batches to respect rate limits
    for i in range(0, len(messages), batch_size):
        batch = messages[i:i + batch_size]
        
        # Create tasks for this batch
        tasks = []
        for msg in batch:
            task = send_whatsapp_message_parallel(
                to_number,
                msg["text"],
                msg.get("media_url"),
                tracker
            )
            tasks.append(task)
        
        # Execute batch in parallel
        batch_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for j, result in enumerate(batch_results):
            if isinstance(result, Exception):
                all_results.append({
                    "success": False,
                    "error": str(result),
                    "message_index": i + j
                })
            else:
                result["message_index"] = i + j
                all_results.append(result)
        
        # Small delay between batches to avoid rate limits
        if i + batch_size < len(messages):
            await asyncio.sleep(0.5)
    
    return all_results


async def send_product_messages_optimized(
    to_number: str,
    intro_text: Optional[str],
    products: List[Dict[str, str]],
    tracker: Optional[PerformanceTracker] = None
):
    """
    Send product messages using parallel sending for optimal performance
    
    Args:
        to_number: Recipient phone number
        intro_text: Optional intro message
        products: List of products with 'name', 'description', 'image_url'
        tracker: Performance tracker
    """
    messages_to_send = []
    
    # Add intro text if present
    if intro_text:
        messages_to_send.append({
            "text": intro_text,
            "media_url": None
        })
    
    # Add product messages
    for i, product in enumerate(products, 1):
        product_message = f"{i}. {product['name']}"
        if product.get('description'):
            product_message += f"\n{product['description']}"
        
        messages_to_send.append({
            "text": product_message,
            "media_url": product.get('image_url')
        })
    
    # Log what we're sending
    logger.info(f"Sending {len(messages_to_send)} messages ({len(products)} products)")
    
    # Send messages using parallel approach
    if len(messages_to_send) <= 3:
        # For small number of messages, send all at once
        results = await send_messages_parallel(to_number, messages_to_send, tracker, batch_size=3)
    else:
        # For larger sets, use hybrid approach: text first, then images in batches
        text_messages = [msg for msg in messages_to_send if not msg.get("media_url")]
        image_messages = [msg for msg in messages_to_send if msg.get("media_url")]
        
        results = []
        
        # Send text messages first (usually just intro)
        if text_messages:
            text_results = await send_messages_parallel(to_number, text_messages, tracker, batch_size=2)
            results.extend(text_results)
            
            # Small delay before images
            if image_messages:
                await asyncio.sleep(0.5)
        
        # Send image messages in batches
        if image_messages:
            image_results = await send_messages_parallel(to_number, image_messages, tracker, batch_size=3)
            results.extend(image_results)
    
    # Log results
    successful = sum(1 for r in results if r.get("success", False))
    total_time = sum(r.get("time_seconds", 0) for r in results)
    
    logger.info(f"Message delivery complete: {successful}/{len(results)} successful, total time: {total_time:.2f}s")
    
    return results


# Export the optimized function to be used in the main webhook
__all__ = ['send_product_messages_optimized', 'send_messages_parallel', 'send_whatsapp_message_parallel']