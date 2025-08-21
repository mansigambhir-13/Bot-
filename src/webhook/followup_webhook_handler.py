"""
Follow-up message handler for WhatsApp webhook
Handles special follow-up system messages and user responses
"""
import logging
from typing import Dict, Any, Optional
from src.tasks.followup_tasks import handle_user_action
from src.services.followup_service import FollowUpService

logger = logging.getLogger(__name__)


class FollowUpWebhookHandler:
    """Handler for follow-up system messages in webhook"""
    
    @staticmethod
    async def is_followup_message(message_body: str, payload: Dict[str, Any]) -> bool:
        """
        Check if this is a follow-up system message
        
        Args:
            message_body: The message body
            payload: The full webhook payload
            
        Returns:
            True if this is a follow-up message
        """
        # Check for system follow-up marker
        if message_body == "SYSTEM_FOLLOWUP":
            return True
            
        # Check for follow-up message in payload
        if payload.get("message_type") == "followup":
            return True
            
        return False
        
    @staticmethod
    async def handle_followup_message(
        from_number: str,
        payload: Dict[str, Any],
        send_message_func
    ) -> bool:
        """
        Handle a follow-up system message
        
        Args:
            from_number: Recipient phone number
            payload: The webhook payload with follow-up data
            send_message_func: Function to send WhatsApp message
            
        Returns:
            True if handled successfully
        """
        try:
            # Extract follow-up message
            followup_message = payload.get("followup_message", "")
            
            if not followup_message:
                logger.error("No follow-up message content found")
                return False
                
            # Send the follow-up message
            await send_message_func(from_number, followup_message)
            
            logger.info(f"Sent follow-up message to {from_number}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error handling follow-up message: {e}")
            return False
            
    @staticmethod
    async def handle_user_response(
        from_number: str,
        message_body: str,
        session_data: Dict[str, Any]
    ) -> Optional[str]:
        """
        Check if user response is related to follow-up messages
        
        Args:
            from_number: User's phone number
            message_body: User's message
            session_data: Current session data
            
        Returns:
            Response message if this is a follow-up response, None otherwise
        """
        try:
            # Normalize message
            normalized_message = message_body.strip().upper()
            
            # Check for follow-up related keywords
            if normalized_message in ["STOP", "UNSUBSCRIBE", "OPT OUT", "OPTOUT"]:
                # User wants to opt out
                await handle_user_action.delay(
                    phone_number=from_number,
                    action="opt_out"
                )
                return "You've been unsubscribed from promotional messages. You'll still receive order updates. Reply 'START' to resubscribe anytime."
                
            elif normalized_message in ["CART", "VIEW CART", "SHOW CART"]:
                # User wants to view cart
                return None  # Let main bot handle cart display
                
            elif normalized_message in ["BUY", "PURCHASE", "CHECKOUT"]:
                # User wants to complete purchase
                return None  # Let main bot handle checkout
                
            elif normalized_message == "DISCOUNT":
                # User wants to apply discount from follow-up
                # Check if there's an active cart discount
                cart_data = session_data.get("fashion", {}).get("cart_items", [])
                if cart_data:
                    return "Great! Your 10% discount has been applied. Use code SAVE10 at checkout. Reply 'BUY' to complete your order."
                else:
                    return "No items in cart to apply discount. Would you like to see our latest collection?"
                    
            elif normalized_message == "TRACK":
                # User wants to track order
                last_order = session_data.get("last_order", {})
                if last_order:
                    order_id = last_order.get("order_id")
                    return f"Your order {order_id} is on the way! Expected delivery in 3-5 business days. We'll update you once it's out for delivery."
                else:
                    return "No recent orders found. Would you like to browse our collection?"
                    
            elif normalized_message in ["REVIEW", "RATE", "FEEDBACK"]:
                # User wants to leave a review
                last_order = session_data.get("last_order", {})
                if last_order:
                    return "Thank you for your interest in leaving a review! Please rate your experience from 1-5 stars and share your feedback."
                else:
                    return "No recent orders to review. Shop with us to share your experience!"
                    
            elif normalized_message.startswith("REVIEW:") or any(char.isdigit() and int(char) in range(1, 6) for char in normalized_message):
                # User is submitting a review
                last_order = session_data.get("last_order", {})
                if last_order:
                    # Extract rating if present
                    rating = None
                    for char in normalized_message:
                        if char.isdigit() and int(char) in range(1, 6):
                            rating = int(char)
                            break
                            
                    # Handle review submission
                    await handle_user_action.delay(
                        phone_number=from_number,
                        action="review_submitted",
                        data={
                            "order_id": last_order.get("order_id"),
                            "rating": rating,
                            "review_text": message_body
                        }
                    )
                    
                    if rating:
                        return f"Thank you for your {rating}-star rating! Your feedback helps us improve. 🙏"
                    else:
                        return "Thank you for your feedback! We appreciate you taking the time to share your experience. 🙏"
                        
            return None  # Not a follow-up related response
            
        except Exception as e:
            logger.error(f"Error handling user response: {e}")
            return None
            
    @staticmethod
    async def check_purchase_completion(
        from_number: str,
        order_data: Dict[str, Any]
    ):
        """
        Notify follow-up system about purchase completion
        
        Args:
            from_number: User's phone number
            order_data: Order details
        """
        try:
            # Trigger purchase completed action
            await handle_user_action.delay(
                phone_number=from_number,
                action="purchase_completed",
                data=order_data
            )
            
            logger.info(f"Notified follow-up system about purchase for {from_number}")
            
        except Exception as e:
            logger.error(f"Error notifying purchase completion: {e}")