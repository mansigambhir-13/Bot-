"""
FollowUp Event Model for MongoDB
Tracks cart additions and orders for automated follow-up messaging
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from beanie import Document
from pydantic import Field
from pymongo import ASCENDING, DESCENDING
import uuid


class FollowUpEvent(Document):
    """
    Model for tracking follow-up events (cart additions, order placements)
    and managing automated messaging schedules
    """
    
    # Event Identity
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()), unique=True)
    user_phone: str = Field(..., description="User's phone number with country code")
    event_type: str = Field(..., description="Type: cart_item_added or order_placed")
    
    # Event Data
    event_data: Dict[str, Any] = Field(..., description="Product/order details and context")
    event_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Follow-up Configuration
    followup_config: Dict[str, Any] = Field(..., description="Message schedule and templates")
    
    # Status Tracking
    status: str = Field(default="active", description="active, completed, cancelled")
    messages_sent: List[Dict[str, Any]] = Field(default_factory=list)
    next_message_due: Optional[datetime] = None
    
    # Completion Information
    completed_at: Optional[datetime] = None
    completion_reason: Optional[str] = None  # user_purchased, user_reviewed, user_opted_out
    
    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "followup_events"
        indexes = [
            "event_id",
            "user_phone", 
            "event_type",
            "status",
            [("next_message_due", ASCENDING)],
            [("user_phone", ASCENDING), ("event_type", ASCENDING)],
            [("status", ASCENDING), ("next_message_due", ASCENDING)],
            [("created_at", DESCENDING)],
            [("user_phone", ASCENDING), ("status", ASCENDING)]
        ]
    
    def update_timestamp(self):
        """Update the last_updated timestamp"""
        self.last_updated = datetime.now(timezone.utc)
    
    async def before_save(self, *args, **kwargs):
        """Update timestamp before saving"""
        self.update_timestamp()
        await super().before_save(*args, **kwargs)
    
    def mark_completed(self, reason: str):
        """Mark event as completed with reason"""
        self.status = "completed"
        self.completed_at = datetime.now(timezone.utc)
        self.completion_reason = reason
        self.next_message_due = None
        self.update_timestamp()
    
    def mark_cancelled(self, reason: str = "user_opted_out"):
        """Mark event as cancelled"""
        self.status = "cancelled"
        self.completed_at = datetime.now(timezone.utc)
        self.completion_reason = reason
        self.next_message_due = None
        self.update_timestamp()
    
    def add_sent_message(self, template: str, sent_at: datetime = None, status: str = "delivered"):
        """Add a sent message to the tracking list"""
        if sent_at is None:
            sent_at = datetime.now(timezone.utc)
        
        message_entry = {
            "template": template,
            "sent_at": sent_at,
            "status": status,
            "message_id": str(uuid.uuid4())
        }
        
        self.messages_sent.append(message_entry)
        self.update_timestamp()
    
    def get_next_scheduled_message(self) -> Optional[Dict[str, Any]]:
        """Get the next message to be sent based on schedule"""
        if self.status != "active" or not self.followup_config.get("schedule"):
            return None
        
        messages_count = len(self.messages_sent)
        schedule = self.followup_config["schedule"]
        
        # Check if we've sent all scheduled messages
        if messages_count >= len(schedule):
            return None
        
        return schedule[messages_count]
    
    def calculate_next_message_due(self) -> Optional[datetime]:
        """Calculate when the next message should be sent"""
        next_message = self.get_next_scheduled_message()
        if not next_message:
            return None
        
        # Calculate due time from event timestamp
        delay_hours = next_message.get("delay_hours", 0)
        due_time = self.event_timestamp.replace(tzinfo=timezone.utc)
        
        # Add delay
        from datetime import timedelta
        due_time += timedelta(hours=delay_hours)
        
        return due_time
    
    def should_send_message(self) -> bool:
        """Check if a message should be sent now"""
        if self.status != "active":
            return False
        
        if not self.next_message_due:
            return False
        
        # Check if message is due (with small buffer for processing delays)
        now = datetime.now(timezone.utc)
        return now >= self.next_message_due
    
    def get_message_template_data(self) -> Dict[str, Any]:
        """Get template data for message personalization"""
        template_data = {
            "user_phone": self.user_phone,
            "event_type": self.event_type,
            "event_data": self.event_data,
            "messages_sent_count": len(self.messages_sent),
            "event_timestamp": self.event_timestamp,
        }
        
        # Extract common fields for easy template access
        if "product" in self.event_data:
            product = self.event_data["product"]
            template_data.update({
                "product_name": product.get("name", ""),
                "product_price": product.get("price", 0),
                "product_size": product.get("size", ""),
                "product_color": product.get("color", ""),
                "product_sku": product.get("sku", "")
            })
        
        if "order_id" in self.event_data:
            template_data["order_id"] = self.event_data["order_id"]
            template_data["total_amount"] = self.event_data.get("total_amount", 0)
        
        return template_data
    
    @classmethod
    async def find_due_messages(cls, limit: int = 100) -> List["FollowUpEvent"]:
        """Find all events with messages due to be sent"""
        now = datetime.now(timezone.utc)
        
        return await cls.find({
            "status": "active",
            "next_message_due": {"$lte": now}
        }).limit(limit).to_list()
    
    @classmethod
    async def find_user_active_events(cls, user_phone: str, event_type: str = None) -> List["FollowUpEvent"]:
        """Find active events for a specific user"""
        query = {
            "user_phone": user_phone,
            "status": "active"
        }
        
        if event_type:
            query["event_type"] = event_type
        
        return await cls.find(query).to_list()
    
    @classmethod
    async def cancel_user_cart_events(cls, user_phone: str, reason: str = "user_purchased"):
        """Cancel all active cart events for a user (e.g., when they purchase)"""
        cart_events = await cls.find({
            "user_phone": user_phone,
            "event_type": "cart_item_added", 
            "status": "active"
        }).to_list()
        
        for event in cart_events:
            event.mark_cancelled(reason)
            await event.save()
        
        return len(cart_events)
    
    @classmethod
    async def complete_user_order_events(cls, user_phone: str, order_id: str = None, reason: str = "user_reviewed"):
        """Complete order events for a user (e.g., when they submit review)"""
        query = {
            "user_phone": user_phone,
            "event_type": "order_placed",
            "status": "active"
        }
        
        if order_id:
            query["event_data.order_id"] = order_id
        
        order_events = await cls.find(query).to_list()
        
        for event in order_events:
            event.mark_completed(reason)
            await event.save()
        
        return len(order_events)


class FollowUpTemplate:
    """Template definitions for follow-up messages"""
    
    CART_TEMPLATES = {
        "cart_gentle_reminder": {
            "message": "Hi {name}! 👕 You left this beautiful {product_name} (₹{product_price}) in your cart. Still interested? Let me know if you need any help!",
            "includes_product_image": True,
            "includes_cart_link": True
        },
        "cart_urgency": {
            "message": "⏰ Don't miss out, {name}! Your {product_name} is still waiting. Only a few left in stock in size {product_size}. Shall I help you complete the order?",
            "includes_product_image": True,
            "includes_stock_info": True
        },
        "cart_discount_offer": {
            "message": "🎉 Special offer just for you, {name}! Get 10% off your {product_name} and complete your purchase now. Limited time offer!",
            "includes_product_image": True,
            "includes_discount_code": True
        }
    }
    
    ORDER_TEMPLATES = {
        "delivery_confirmation": {
            "message": "Hi {name}! 📦 Did you receive your {product_name} (Order: {order_id})? Hope you love it!",
            "includes_order_details": True
        },
        "review_request": {
            "message": "Hi {name}! 🌟 How are you loving your {product_name}? We'd love to hear your thoughts and see how it looks on you! Share your review: ⭐⭐⭐⭐⭐",
            "includes_review_link": True,
            "includes_product_image": True
        },
        "review_reminder": {
            "message": "Hi {name}! 💭 We'd still love your feedback on {product_name}. Your review helps other customers make great choices! ⭐",
            "includes_review_link": True
        }
    }
    
    @classmethod
    def get_template(cls, template_name: str) -> Optional[Dict[str, Any]]:
        """Get template by name"""
        all_templates = {**cls.CART_TEMPLATES, **cls.ORDER_TEMPLATES}
        return all_templates.get(template_name)
    
    @classmethod
    def render_message(cls, template_name: str, template_data: Dict[str, Any]) -> str:
        """Render a message template with data"""
        template = cls.get_template(template_name)
        if not template:
            return f"Template '{template_name}' not found"
        
        try:
            message = template["message"].format(**template_data)
            return message
        except KeyError as e:
            return f"Missing template data: {e}"