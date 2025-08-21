"""
FollowUp Service for managing follow-up events
Handles creation, updates, and queries for follow-up events
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
import uuid
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import Document
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)


class FollowUpService:
    """Service for managing follow-up events and their lifecycle"""
    
    def __init__(self):
        """Initialize the FollowUp service"""
        self.mongo_uri = os.getenv("MONGODB_URI")
        self.db_name = os.getenv("DB_NAME", "Core_db")  # Changed to Core_db
        self.client = None
        self.db = None
        self.collection = None
        
    async def connect(self):
        """Connect to MongoDB"""
        if not self.mongo_uri:
            raise ValueError("MONGODB_URI environment variable is required")
            
        self.client = AsyncIOMotorClient(self.mongo_uri)
        self.db = self.client[self.db_name]
        self.collection = self.db["followup_events"]
        
        # Create indexes for efficient queries
        await self._create_indexes()
        
        logger.info(f"Connected to MongoDB database: {self.db_name}")
        
    async def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")
            
    async def _create_indexes(self):
        """Create necessary indexes for the followup_events collection"""
        try:
            # Index for finding events by user phone
            await self.collection.create_index("user_phone")
            
            # Index for finding active events
            await self.collection.create_index("status")
            
            # Compound index for finding due messages
            await self.collection.create_index([
                ("status", 1),
                ("next_message_due", 1)
            ])
            
            # Index for event type queries
            await self.collection.create_index("event_type")
            
            # Compound index for user + event type + status
            await self.collection.create_index([
                ("user_phone", 1),
                ("event_type", 1),
                ("status", 1)
            ])
            
            logger.info("Created indexes for followup_events collection")
            
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")
            
    async def create_cart_event(
        self,
        user_phone: str,
        product: Dict[str, Any],
        cart_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create a follow-up event for cart abandonment
        
        Args:
            user_phone: User's phone number
            product: Product details added to cart
            cart_data: Current cart information
            
        Returns:
            Created event document
        """
        try:
            event_id = str(uuid.uuid4())
            
            # Calculate next message time (2 hours from now)
            next_message_time = datetime.now(timezone.utc) + timedelta(hours=2)
            
            event = {
                "event_id": event_id,
                "user_phone": user_phone,
                "event_type": "cart_item_added",
                "event_data": {
                    "product": {
                        "sku": product.get("sku"),
                        "name": product.get("name"),
                        "price": product.get("price"),
                        "size": product.get("size"),
                        "color": product.get("color"),
                        "image_url": product.get("image_url", product.get("main_image_url")),
                        "category": product.get("category")
                    },
                    "cart_item_id": cart_data.get("cart_item_id"),
                    "quantity": cart_data.get("quantity", 1),
                    "total_cart_value": cart_data.get("total_value", 0),
                    "cart_item_count": cart_data.get("total_items", 1)
                },
                "event_timestamp": datetime.now(timezone.utc),
                "followup_config": {
                    "message_type": "cart_reminder",
                    "schedule": [
                        {"delay_hours": 2, "template": "cart_gentle_reminder"},
                        {"delay_hours": 24, "template": "cart_urgency"},
                        {"delay_hours": 72, "template": "cart_discount_offer"}
                    ],
                    "max_messages": 3,
                    "stop_on_purchase": True
                },
                "status": "active",
                "messages_sent": [],
                "next_message_due": next_message_time,
                "created_at": datetime.now(timezone.utc),
                "last_updated": datetime.now(timezone.utc)
            }
            
            # Insert event
            result = await self.collection.insert_one(event)
            
            logger.info(f"Created cart follow-up event {event_id} for {user_phone}")
            
            return event
            
        except Exception as e:
            logger.error(f"Error creating cart event: {e}")
            raise
            
    async def create_order_event(
        self,
        user_phone: str,
        order_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create a follow-up event for order review
        
        Args:
            user_phone: User's phone number
            order_data: Order details
            
        Returns:
            Created event document
        """
        try:
            event_id = str(uuid.uuid4())
            
            # Calculate next message time (1 day from now)
            next_message_time = datetime.now(timezone.utc) + timedelta(days=1)
            
            event = {
                "event_id": event_id,
                "user_phone": user_phone,
                "event_type": "order_placed",
                "event_data": {
                    "order_id": order_data.get("order_id"),
                    "items": order_data.get("items", []),
                    "total_amount": order_data.get("total_amount", 0),
                    "order_status": "confirmed",
                    "expected_delivery": order_data.get(
                        "expected_delivery",
                        (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
                    )
                },
                "event_timestamp": datetime.now(timezone.utc),
                "followup_config": {
                    "message_type": "review_request",
                    "schedule": [
                        {"delay_hours": 24, "template": "delivery_confirmation"},
                        {"delay_hours": 168, "template": "review_request"},  # 7 days
                        {"delay_hours": 336, "template": "review_reminder"}   # 14 days
                    ],
                    "max_messages": 3,
                    "stop_on_review": True
                },
                "status": "active",
                "messages_sent": [],
                "next_message_due": next_message_time,
                "created_at": datetime.now(timezone.utc),
                "last_updated": datetime.now(timezone.utc)
            }
            
            # Insert event
            result = await self.collection.insert_one(event)
            
            logger.info(f"Created order follow-up event {event_id} for {user_phone}")
            
            return event
            
        except Exception as e:
            logger.error(f"Error creating order event: {e}")
            raise
            
    async def get_due_events(
        self,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get all events that are due for message sending
        
        Args:
            limit: Maximum number of events to retrieve
            
        Returns:
            List of due events
        """
        try:
            current_time = datetime.now(timezone.utc)
            
            # Find active events with due messages
            cursor = self.collection.find({
                "status": "active",
                "next_message_due": {"$lte": current_time}
            }).limit(limit)
            
            events = await cursor.to_list(length=limit)
            
            logger.info(f"Found {len(events)} due events")
            
            return events
            
        except Exception as e:
            logger.error(f"Error getting due events: {e}")
            return []
            
    async def mark_message_sent(
        self,
        event_id: str,
        message_data: Dict[str, Any]
    ) -> bool:
        """
        Mark a message as sent and update next message time
        
        Args:
            event_id: Event ID
            message_data: Message details (template used, timestamp, etc.)
            
        Returns:
            Success status
        """
        try:
            # Get the event
            event = await self.collection.find_one({"event_id": event_id})
            
            if not event:
                logger.warning(f"Event {event_id} not found")
                return False
                
            # Add to messages sent
            messages_sent = event.get("messages_sent", [])
            messages_sent.append({
                "sent_at": datetime.now(timezone.utc),
                "template": message_data.get("template"),
                "message_id": message_data.get("message_id"),
                "status": "sent"
            })
            
            # Calculate next message time
            schedule = event.get("followup_config", {}).get("schedule", [])
            current_message_count = len(messages_sent)
            
            next_message_due = None
            if current_message_count < len(schedule):
                # Get the next scheduled message
                next_schedule = schedule[current_message_count]
                next_message_due = datetime.now(timezone.utc) + timedelta(
                    hours=next_schedule.get("delay_hours", 24)
                )
            else:
                # All messages sent, mark as completed
                await self.complete_event(event_id, "all_messages_sent")
                return True
                
            # Update event
            result = await self.collection.update_one(
                {"event_id": event_id},
                {
                    "$set": {
                        "messages_sent": messages_sent,
                        "next_message_due": next_message_due,
                        "last_updated": datetime.now(timezone.utc)
                    }
                }
            )
            
            logger.info(f"Marked message sent for event {event_id}")
            
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error marking message sent: {e}")
            return False
            
    async def cancel_event(
        self,
        event_id: str,
        reason: str
    ) -> bool:
        """
        Cancel a follow-up event
        
        Args:
            event_id: Event ID
            reason: Cancellation reason
            
        Returns:
            Success status
        """
        try:
            result = await self.collection.update_one(
                {"event_id": event_id},
                {
                    "$set": {
                        "status": "cancelled",
                        "completion_reason": reason,
                        "completed_at": datetime.now(timezone.utc),
                        "next_message_due": None,
                        "last_updated": datetime.now(timezone.utc)
                    }
                }
            )
            
            logger.info(f"Cancelled event {event_id} with reason: {reason}")
            
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error cancelling event: {e}")
            return False
            
    async def complete_event(
        self,
        event_id: str,
        reason: str
    ) -> bool:
        """
        Mark an event as completed
        
        Args:
            event_id: Event ID
            reason: Completion reason
            
        Returns:
            Success status
        """
        try:
            result = await self.collection.update_one(
                {"event_id": event_id},
                {
                    "$set": {
                        "status": "completed",
                        "completion_reason": reason,
                        "completed_at": datetime.now(timezone.utc),
                        "next_message_due": None,
                        "last_updated": datetime.now(timezone.utc)
                    }
                }
            )
            
            logger.info(f"Completed event {event_id} with reason: {reason}")
            
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error completing event: {e}")
            return False
            
    async def cancel_user_cart_events(
        self,
        user_phone: str,
        reason: str = "user_action"
    ) -> int:
        """
        Cancel all active cart events for a user
        
        Args:
            user_phone: User's phone number
            reason: Cancellation reason
            
        Returns:
            Number of events cancelled
        """
        try:
            result = await self.collection.update_many(
                {
                    "user_phone": user_phone,
                    "event_type": "cart_item_added",
                    "status": "active"
                },
                {
                    "$set": {
                        "status": "cancelled",
                        "completion_reason": reason,
                        "completed_at": datetime.now(timezone.utc),
                        "next_message_due": None,
                        "last_updated": datetime.now(timezone.utc)
                    }
                }
            )
            
            logger.info(f"Cancelled {result.modified_count} cart events for {user_phone}")
            
            return result.modified_count
            
        except Exception as e:
            logger.error(f"Error cancelling user cart events: {e}")
            return 0
            
    async def get_user_events(
        self,
        user_phone: str,
        event_type: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all events for a user with optional filters
        
        Args:
            user_phone: User's phone number
            event_type: Optional event type filter
            status: Optional status filter
            
        Returns:
            List of user events
        """
        try:
            query = {"user_phone": user_phone}
            
            if event_type:
                query["event_type"] = event_type
                
            if status:
                query["status"] = status
                
            cursor = self.collection.find(query).sort("created_at", -1)
            events = await cursor.to_list(length=None)
            
            logger.info(f"Found {len(events)} events for {user_phone}")
            
            return events
            
        except Exception as e:
            logger.error(f"Error getting user events: {e}")
            return []
            
    async def check_quiet_hours(self) -> bool:
        """
        Check if current time is within quiet hours (10 PM - 9 AM)
        
        Returns:
            True if within quiet hours, False otherwise
        """
        current_hour = datetime.now(timezone.utc).hour
        
        # Convert to IST (UTC+5:30)
        ist_hour = (current_hour + 5) % 24
        if current_hour >= 18:  # After 6:30 PM UTC
            ist_hour = (current_hour + 6) % 24
            
        # Quiet hours: 10 PM to 9 AM IST
        return ist_hour >= 22 or ist_hour < 9
        
    async def get_user_message_count_today(
        self,
        user_phone: str
    ) -> int:
        """
        Get count of follow-up messages sent to user today
        
        Args:
            user_phone: User's phone number
            
        Returns:
            Count of messages sent today
        """
        try:
            # Get start of today in UTC
            today_start = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            
            # Find all events for user
            cursor = self.collection.find({"user_phone": user_phone})
            events = await cursor.to_list(length=None)
            
            # Count messages sent today
            message_count = 0
            for event in events:
                messages_sent = event.get("messages_sent", [])
                for message in messages_sent:
                    sent_at = message.get("sent_at")
                    if sent_at and sent_at >= today_start:
                        message_count += 1
                        
            return message_count
            
        except Exception as e:
            logger.error(f"Error getting user message count: {e}")
            return 0