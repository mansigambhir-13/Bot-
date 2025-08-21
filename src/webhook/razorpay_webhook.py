"""
Razorpay Webhook Handler
Handles payment webhooks from Razorpay for order payment status updates
"""

import os
import json
import hmac
import hashlib
from typing import Dict, Any, Optional
from datetime import datetime, timezone

from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse
import structlog
from dotenv import load_dotenv
import redis
import httpx

# Load environment variables
load_dotenv()

logger = structlog.get_logger()

# Create FastAPI app for webhook endpoint
webhook_app = FastAPI(title="Razorpay Webhook Handler")


def verify_webhook_signature(
    body: str,
    signature: str,
    secret: str
) -> bool:
    """Verify Razorpay webhook signature
    
    Args:
        body: Raw request body
        signature: X-Razorpay-Signature header value
        secret: Webhook secret from Razorpay dashboard
        
    Returns:
        True if signature is valid, False otherwise
    """
    expected_signature = hmac.new(
        secret.encode('utf-8'),
        body.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(expected_signature, signature)


async def notify_client_payment_completed(
    payment_id: str,
    phone_number: str,
    amount: float,
    method: str = None,
    email: str = None
) -> None:
    """Notify MCP client that payment is completed so it can call place_order tool
    
    Args:
        payment_id: Razorpay payment ID
        phone_number: Customer phone number from notes
        amount: Payment amount in rupees
        method: Payment method used
        email: Customer email
    """
    try:
        # Connect to Redis to update session with payment completion
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        redis_db = int(os.getenv("REDIS_DB", 0))
        
        redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            decode_responses=True
        )
        
        # Get session with pending order
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        if not session_data_str:
            logger.error(f"No session found for {phone_number}")
            return
        
        session_data = json.loads(session_data_str)
        
        # Update session with payment completion info
        # This will signal to the MCP client that payment is completed
        session_data["payment_completed"] = {
            "payment_id": payment_id,
            "amount": amount,
            "method": method,
            "email": email,
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "status": "completed",
            "ready_for_order_placement": True
        }
        
        # Also update payment_state for consistency
        session_data["payment_state"] = {
            "payment_link_id": session_data.get('payment_state', {}).get('payment_link_id'),
            "payment_link_url": session_data.get('payment_state', {}).get('payment_link_url'),
            "amount": amount,
            "currency": "INR",
            "status": "completed",
            "payment_id": payment_id,
            "completed_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Mark conversation flow as payment webhook
        session_data["conversation_flow_state"] = "payment_webhook_received"
        
        # Save updated session
        session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
        redis_client.setex(
            session_key,
            session_ttl,
            json.dumps(session_data)
        )
        
        logger.info(f"Payment completion notification stored for {phone_number}. Payment ID: {payment_id}")
        
        # Send order confirmation to Twilio webhook
        await notify_twilio_order_confirmation(
            payment_id=payment_id,
            order_id=session_data.get("order_id", ""),
            amount=amount,
            phone_number=phone_number
        )
        
    except Exception as e:
        logger.error(f"Error placing order after payment: {e}", exc_info=True)


async def notify_twilio_order_confirmation(
    payment_id: str,
    order_id: str,
    amount: float,
    phone_number: str,
    payment_method: str = "razorpay"
) -> bool:
    """Send order confirmation details to Twilio webhook for processing"""
    try:
        logger.info(f"Sending order confirmation to Twilio webhook: {payment_id}")
        
        # Connect to Redis to get session data
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        redis_db = int(os.getenv("REDIS_DB", 0))
        
        redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            decode_responses=True
        )
        
        # Get session data for order details
        session_key = f"session:{phone_number}"
        session_data_str = redis_client.get(session_key)
        
        if not session_data_str:
            logger.error(f"No session found for {phone_number}")
            return False
        
        session = json.loads(session_data_str)
        order_state = session.get('order_state', {})
        
        # Prepare order confirmation payload
        order_confirmation_payload = {
            "phone_number": phone_number,
            "payment_id": payment_id,
            "amount": amount,
            "order_details": {
                "payment_method": payment_method,
                "razorpay_order_id": order_id,
                "selected_items": order_state.get('selected_items', []),
                "delivery_address": order_state.get('delivery_address', 'Delhi'),
                "customer_name": order_state.get('customer_name', 'Yathrath'),
                "timestamp": datetime.now().isoformat()
            }
        }
        
        # Send to Twilio webhook order confirmation endpoint
        # In Docker, use container name; for local development, use localhost
        in_docker = os.path.exists('/.dockerenv') or os.getenv('DOCKER_ENV') == 'true'
        if in_docker:
            twilio_webhook_url = "http://clothing-bot-main:8000"
        else:
            twilio_webhook_url = os.getenv("TWILIO_WEBHOOK_URL", "http://localhost:8000")
        order_confirmation_url = f"{twilio_webhook_url}/webhook/order-confirmation"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    order_confirmation_url,
                    json=order_confirmation_payload,
                    timeout=15.0
                )
                
                if response.status_code == 200:
                    logger.info(f"Successfully sent order confirmation to Twilio webhook: {payment_id}")
                    
                    # Send WhatsApp notification to user about payment receipt
                    await send_payment_received_notification(phone_number, payment_id, amount)
                    
                    return True
                else:
                    logger.error(f"Twilio webhook order confirmation failed with status {response.status_code}: {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Failed to send order confirmation to Twilio webhook: {e}")
            return False
        
    except Exception as e:
        logger.error(f"Error sending order confirmation to Twilio webhook: {e}", exc_info=True)
        return False


async def send_payment_received_notification(
    contact: str,
    payment_id: str,
    amount: float
) -> None:
    """Send payment received notification via WhatsApp"""
    try:
        from twilio.rest import Client
        
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        from_number = os.getenv('TWILIO_WHATSAPP_NUMBER', os.getenv('TWILIO_PHONE_NUMBER'))
        
        if not account_sid or not auth_token or not from_number:
            logger.error("Twilio credentials not configured")
            return
        
        client = Client(account_sid, auth_token)
        
        # Format phone number
        if not contact.startswith('+'):
            if contact.startswith('91'):
                contact = f"+{contact}"
            else:
                contact = f"+91{contact}"
        
        to_number = f"whatsapp:{contact}"
        
        message = f"💳 Payment Received!\n\nYour payment of ₹{amount} has been successfully received.\n\nWe're now processing your order and will send you the order confirmation shortly.\n\nPayment ID: {payment_id}\n\nThank you! 🙏"
        
        client.messages.create(
            body=message,
            from_=f"whatsapp:{from_number}",
            to=to_number
        )
        
        logger.info(f"Payment received notification sent to {contact}")
        
    except Exception as e:
        logger.error(f"Error sending payment notification: {e}")


async def send_order_confirmation(
    contact: str,
    order_id: str,
    amount: float,
    product_name: str
) -> None:
    """Send order confirmation via WhatsApp"""
    try:
        from twilio.rest import Client
        
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        from_number = os.getenv('TWILIO_WHATSAPP_NUMBER', os.getenv('TWILIO_PHONE_NUMBER'))
        
        if not account_sid or not auth_token or not from_number:
            logger.error("Twilio credentials not configured")
            return
        
        client = Client(account_sid, auth_token)
        
        # Format phone number
        if not contact.startswith('+'):
            if contact.startswith('91'):
                contact = f"+{contact}"
            else:
                contact = f"+91{contact}"
        
        to_number = f"whatsapp:{contact}"
        
        message = f"✅ Order Confirmed!\n\nYour order #{order_id} for {product_name} has been placed successfully.\n\nAmount paid: ₹{amount}\nExpected delivery: 3-5 business days\n\nThank you for your purchase! 🛍️"
        
        client.messages.create(
            body=message,
            from_=f"whatsapp:{from_number}",
            to=to_number
        )
        
        logger.info(f"Order confirmation sent to {contact}")
        
    except Exception as e:
        logger.error(f"Error sending order confirmation: {e}")


async def send_order_failure_notification(
    contact: str,
    product_name: str
) -> None:
    """Send order failure notification via WhatsApp"""
    try:
        from twilio.rest import Client
        
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        from_number = os.getenv('TWILIO_WHATSAPP_NUMBER', os.getenv('TWILIO_PHONE_NUMBER'))
        
        client = Client(account_sid, auth_token)
        
        if not contact.startswith('+'):
            contact = f"+91{contact}"
        
        message = f"⚠️ Order Processing Issue\n\nWe received your payment but encountered an issue creating your order for {product_name}.\n\nOur team has been notified and will contact you shortly to resolve this.\n\nYour payment is safe and will be refunded if we cannot fulfill your order."
        
        client.messages.create(
            body=message,
            from_=f"whatsapp:{from_number}",
            to=f"whatsapp:{contact}"
        )
        
    except Exception as e:
        logger.error(f"Error sending failure notification: {e}")


async def update_order_payment_status(
    payment_id: str,
    order_id: str,
    status: str,
    amount: float,
    method: str = None,
    email: str = None,
    contact: str = None
) -> None:
    """Update order payment status in Redis session
    
    Args:
        payment_id: Razorpay payment ID
        order_id: Order ID from notes
        status: Payment status
        amount: Payment amount in rupees
        method: Payment method used
        email: Customer email
        contact: Customer contact
    """
    try:
        # Connect to Redis
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        redis_db = int(os.getenv("REDIS_DB", 0))
        
        redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            decode_responses=True
        )
        
        # Find session with this order
        # We need to search through sessions to find the one with this order
        # In production, you might want to maintain an order-to-session mapping
        
        # For now, we'll use the contact number if available
        if contact:
            # Clean contact number (remove country code if present)
            if contact.startswith("+91"):
                contact = contact[3:]
            elif contact.startswith("91") and len(contact) == 12:
                contact = contact[2:]
            
            session_key = f"session:{contact}"
            session_data_str = redis_client.get(session_key)
            
            if session_data_str:
                session_data = json.loads(session_data_str)
                last_order = session_data.get("last_order", {})
                
                # Update if this is the correct order
                if last_order.get("order_id") == order_id:
                    last_order["payment_id"] = payment_id
                    last_order["payment_status"] = "completed" if status == "captured" else status
                    last_order["payment_method"] = method
                    last_order["payment_completed_at"] = datetime.utcnow().isoformat()
                    
                    session_data["last_order"] = last_order
                    
                    # Save updated session
                    session_ttl = int(os.getenv('SESSION_EXPIRY', 3600))
                    redis_client.setex(
                        session_key,
                        session_ttl,
                        json.dumps(session_data)
                    )
                    
                    logger.info(f"Updated payment status for order {order_id} in session {contact}")
        
        # Also store payment info separately for reference
        payment_key = f"payment:{payment_id}"
        payment_data = {
            "payment_id": payment_id,
            "order_id": order_id,
            "status": status,
            "amount": amount,
            "method": method,
            "email": email,
            "contact": contact,
            "updated_at": datetime.utcnow().isoformat()
        }
        
        redis_client.setex(
            payment_key,
            86400,  # 24 hours
            json.dumps(payment_data)
        )
        
    except Exception as e:
        logger.error(f"Error updating order payment status: {e}")


async def send_payment_notification(
    contact: str,
    order_id: str,
    payment_status: str,
    amount: float
) -> None:
    """Send WhatsApp notification about payment status
    
    Args:
        contact: Customer phone number
        order_id: Order ID
        payment_status: Payment status
        amount: Payment amount
    """
    try:
        # Import Twilio client
        from twilio.rest import Client
        
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        from_number = os.getenv('TWILIO_WHATSAPP_NUMBER', 'whatsapp:+14155238886')
        
        if not account_sid or not auth_token or not from_number:
            logger.error("Twilio credentials not configured")
            return
        
        client = Client(account_sid, auth_token)
        
        # Format phone number
        if not contact.startswith('+'):
            if contact.startswith('91'):
                contact = f"+{contact}"
            else:
                contact = f"+91{contact}"
        
        to_number = f"whatsapp:{contact}"
        
        # Create message based on status
        if payment_status == "captured":
            message = f"✅ Payment Successful!\n\nYour payment of ₹{amount:.2f} for Order #{order_id} has been received.\n\nThank you for your purchase! 🛍️"
        elif payment_status == "failed":
            message = f"❌ Payment Failed\n\nYour payment for Order #{order_id} could not be processed.\n\nPlease try again or contact support if you need assistance."
        else:
            message = f"ℹ️ Payment Update\n\nYour payment for Order #{order_id} is {payment_status}.\n\nAmount: ₹{amount:.2f}"
        
        # Send message
        client.messages.create(
            body=message,
            from_=from_number,
            to=to_number
        )
        
        logger.info(f"Payment notification sent to {contact}")
        
    except Exception as e:
        logger.error(f"Error sending payment notification: {e}")


@webhook_app.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: Optional[str] = Header(None)
):
    """Handle Razorpay webhook events
    
    Args:
        request: FastAPI request object
        x_razorpay_signature: Webhook signature header
        
    Returns:
        JSON response acknowledging the webhook
    """
    try:
        # Get raw body
        body = await request.body()
        body_str = body.decode('utf-8')
        
        # Parse JSON
        try:
            data = json.loads(body_str)
        except json.JSONDecodeError:
            logger.error("Invalid JSON in webhook body")
            raise HTTPException(status_code=400, detail="Invalid JSON")
        
        # Verify signature if webhook secret is configured
        webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")
        if webhook_secret and x_razorpay_signature:
            if not verify_webhook_signature(body_str, x_razorpay_signature, webhook_secret):
                logger.error("Invalid webhook signature")
                raise HTTPException(status_code=401, detail="Invalid signature")
        
        # Extract event type and payload
        event = data.get("event")
        payload = data.get("payload", {})
        
        logger.info(f"Received Razorpay webhook: {event}")
        
        # Handle different event types
        if event == "payment.captured":
            # Payment successfully captured - Now place the actual order
            payment = payload.get("payment", {}).get("entity", {})
            payment_id = payment.get("id")
            amount = payment.get("amount", 0) / 100  # Convert from paise
            status = payment.get("status")
            method = payment.get("method")
            email = payment.get("email")
            contact = payment.get("contact")
            notes = payment.get("notes", {})
            
            # Handle notes - can be dict, list, or None
            phone = None
            if isinstance(notes, dict):
                phone = notes.get("phone")
            elif isinstance(notes, list) and len(notes) > 0:
                # If notes is a list, look for phone in the first item or iterate
                for note in notes:
                    if isinstance(note, dict) and "phone" in note:
                        phone = note["phone"]
                        break
            
            # Fallback to contact if phone not found in notes
            if not phone and contact:
                phone = contact
            
            logger.info(f"Payment captured: {payment_id}, phone: {phone}")
            
            # Notify MCP client that payment is completed
            if phone:
                await notify_client_payment_completed(
                    payment_id=payment_id,
                    phone_number=phone,
                    amount=amount,
                    method=method,
                    email=email
                )
        
        elif event == "payment.failed":
            # Payment failed
            payment = payload.get("payment", {}).get("entity", {})
            payment_id = payment.get("id")
            amount = payment.get("amount", 0) / 100
            status = "failed"
            contact = payment.get("contact")
            notes = payment.get("notes", {})
            
            # Handle notes - can be dict, list, or None
            order_id = None
            if isinstance(notes, dict):
                order_id = notes.get("order_id")
            elif isinstance(notes, list) and len(notes) > 0:
                # If notes is a list, look for order_id in the first item or iterate
                for note in notes:
                    if isinstance(note, dict) and "order_id" in note:
                        order_id = note["order_id"]
                        break
            
            logger.info(f"Payment failed: {payment_id} for order {order_id}")
            
            if order_id and contact:
                await send_payment_notification(
                    contact=contact,
                    order_id=order_id,
                    payment_status=status,
                    amount=amount
                )
        
        elif event == "payment_link.paid":
            # Payment link paid
            payment_link = payload.get("payment_link", {}).get("entity", {})
            payment_link_id = payment_link.get("id")
            amount = payment_link.get("amount_paid", 0) / 100
            customer = payment_link.get("customer", {})
            contact = customer.get("contact")
            notes = payment_link.get("notes", {})
            
            # Handle notes - can be dict, list, or None
            phone = None
            if isinstance(notes, dict):
                phone = notes.get("phone")
            elif isinstance(notes, list) and len(notes) > 0:
                # If notes is a list, look for phone in the first item or iterate
                for note in notes:
                    if isinstance(note, dict) and "phone" in note:
                        phone = note["phone"]
                        break
            
            # Fallback to contact if phone not found in notes
            if not phone and contact:
                phone = contact
            
            logger.info(f"Payment link paid: {payment_link_id} for phone {phone}")
            
            # For payment link paid event, we need to wait for payment.captured
            # which will trigger the actual order placement
        
        # Return success response
        return JSONResponse(
            status_code=200,
            content={"status": "success", "message": "Webhook processed"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing webhook: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Internal server error"}
        )


@webhook_app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "razorpay-webhook"}


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("RAZORPAY_WEBHOOK_PORT", 8001))
    
    logger.info(f"Starting Razorpay webhook server on port {port}")
    uvicorn.run(
        webhook_app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )