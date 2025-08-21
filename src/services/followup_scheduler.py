"""
FollowUp Scheduler Service
Handles background processing of follow-up messages
"""
import logging
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
import os
from dotenv import load_dotenv
from src.services.followup_service import FollowUpService
from src.templates.followup_messages import FollowUpMessageTemplates
import httpx
import redis
import json

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)


class FollowUpScheduler:
    """Scheduler for processing follow-up messages"""
    
    def __init__(self):
        """Initialize the scheduler"""
        self.followup_service = FollowUpService()
        self.message_templates = FollowUpMessageTemplates()
        self.running = False
        self.check_interval = int(os.getenv("FOLLOWUP_CHECK_INTERVAL", 3600))  # 1 hour default
        self.max_messages_per_user_per_day = int(os.getenv("MAX_FOLLOWUP_MESSAGES_PER_DAY", 1))
        
        # Redis connection for session data
        self.redis_config = {
            'host': os.getenv('REDIS_HOST', 'localhost'),
            'port': int(os.getenv('REDIS_PORT', 6379)),
            'db': int(os.getenv('REDIS_DB', 0))
        }
        
        # WhatsApp webhook URL
        self.webhook_url = os.getenv("WHATSAPP_WEBHOOK_URL", "http://localhost:8000/whatsapp/webhook")
        
    async def start(self):
        """Start the scheduler"""
        logger.info("Starting FollowUp Scheduler")
        
        # Connect to services
        await self.followup_service.connect()
        
        self.running = True
        
        # Run the scheduler loop
        while self.running:
            try:
                await self.process_due_events()
                
                # Wait before next check
                logger.info(f"Waiting {self.check_interval} seconds before next check")
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
                
    async def stop(self):
        """Stop the scheduler"""
        logger.info("Stopping FollowUp Scheduler")
        self.running = False
        await self.followup_service.disconnect()
        
    async def process_due_events(self):
        """Process all events that are due for messages"""
        try:
            # Check if in quiet hours
            if await self.followup_service.check_quiet_hours():
                logger.info("Currently in quiet hours (10 PM - 9 AM), skipping processing")
                return
                
            # Get due events
            due_events = await self.followup_service.get_due_events(limit=100)
            
            logger.info(f"Processing {len(due_events)} due events")
            
            for event in due_events:
                try:
                    await self.process_event(event)
                except Exception as e:
                    logger.error(f"Error processing event {event.get('event_id')}: {e}")
                    
        except Exception as e:
            logger.error(f"Error in process_due_events: {e}")
            
    async def process_event(self, event: Dict[str, Any]):
        """Process a single follow-up event"""
        try:
            user_phone = event.get("user_phone")
            event_id = event.get("event_id")
            event_type = event.get("event_type")
            
            logger.info(f"Processing event {event_id} for {user_phone}")
            
            # Check daily message limit
            message_count_today = await self.followup_service.get_user_message_count_today(user_phone)
            if message_count_today >= self.max_messages_per_user_per_day:
                logger.info(f"User {user_phone} already received {message_count_today} messages today, skipping")
                # Reschedule for tomorrow
                await self._reschedule_event(event_id, hours=24)
                return
                
            # Get user session data
            user_data = await self._get_user_session_data(user_phone)
            
            # Determine which message to send
            messages_sent = event.get("messages_sent", [])
            schedule = event.get("followup_config", {}).get("schedule", [])
            
            if len(messages_sent) >= len(schedule):
                logger.warning(f"All messages already sent for event {event_id}")
                await self.followup_service.complete_event(event_id, "all_messages_sent")
                return
                
            # Get the next message template
            next_message_index = len(messages_sent)
            next_message_config = schedule[next_message_index]
            template_name = next_message_config.get("template")
            
            # Generate personalized message
            message_content = await self._generate_message(
                event_type=event_type,
                template_name=template_name,
                event_data=event.get("event_data", {}),
                user_data=user_data
            )
            
            # Send message via WhatsApp
            success = await self._send_whatsapp_message(user_phone, message_content)
            
            if success:
                # Mark message as sent
                await self.followup_service.mark_message_sent(
                    event_id=event_id,
                    message_data={
                        "template": template_name,
                        "content": message_content
                    }
                )
                logger.info(f"Successfully sent {template_name} message for event {event_id}")
            else:
                logger.error(f"Failed to send message for event {event_id}")
                # Retry in 1 hour
                await self._reschedule_event(event_id, hours=1)
                
        except Exception as e:
            logger.error(f"Error processing event: {e}")
            
    async def _get_user_session_data(self, phone_number: str) -> Dict[str, Any]:
        """Get user session data from Redis"""
        try:
            redis_client = redis.Redis(
                host=self.redis_config['host'],
                port=self.redis_config['port'],
                db=self.redis_config['db'],
                decode_responses=True
            )
            
            session_key = f"session:{phone_number}"
            session_data_str = redis_client.get(session_key)
            
            if session_data_str:
                session_data = json.loads(session_data_str)
                return {
                    "name": session_data.get("user_data", {}).get("user_info", {}).get("name", "Customer"),
                    "location": session_data.get("user_data", {}).get("user_info", {}).get("location", ""),
                    "purchase_history": session_data.get("user_data", {}).get("user_purchase_pattern", {}),
                    "preferences": session_data.get("user_data", {}).get("user_behavioural_pattern", {})
                }
            else:
                return {"name": "Customer"}
                
        except Exception as e:
            logger.error(f"Error getting user session data: {e}")
            return {"name": "Customer"}
            
    async def _generate_message(
        self,
        event_type: str,
        template_name: str,
        event_data: Dict[str, Any],
        user_data: Dict[str, Any]
    ) -> str:
        """Generate personalized message content"""
        try:
            # Get template
            template = self.message_templates.get_template(event_type, template_name)
            
            if not template:
                logger.error(f"Template {template_name} not found for {event_type}")
                return "We have an update for you!"
                
            # Prepare context for template
            context = {
                "user_name": user_data.get("name", "Customer"),
                "user_location": user_data.get("location", ""),
                **event_data
            }
            
            # Generate message
            message = self.message_templates.render_template(template, context)
            
            return message
            
        except Exception as e:
            logger.error(f"Error generating message: {e}")
            return "We have an update for you!"
            
    async def _send_whatsapp_message(self, phone_number: str, message: str) -> bool:
        """Send message via WhatsApp webhook"""
        try:
            # Prepare webhook payload
            payload = {
                "from": phone_number,
                "body": "SYSTEM_FOLLOWUP",  # Special marker for follow-up messages
                "followup_message": message,
                "message_type": "followup"
            }
            
            # Send to webhook
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    logger.info(f"Successfully sent follow-up message to {phone_number}")
                    return True
                else:
                    logger.error(f"Failed to send message: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error sending WhatsApp message: {e}")
            return False
            
    async def _reschedule_event(self, event_id: str, hours: int):
        """Reschedule an event for later"""
        try:
            # Get the event first
            event = await self.followup_service.collection.find_one({"event_id": event_id})
            
            if not event:
                return
                
            # Calculate new time
            new_time = datetime.now(timezone.utc) + timedelta(hours=hours)
            
            # Update next message due time
            await self.followup_service.collection.update_one(
                {"event_id": event_id},
                {
                    "$set": {
                        "next_message_due": new_time,
                        "last_updated": datetime.now(timezone.utc)
                    }
                }
            )
            
            logger.info(f"Rescheduled event {event_id} for {hours} hours later")
            
        except Exception as e:
            logger.error(f"Error rescheduling event: {e}")
            
    async def handle_user_action(
        self,
        phone_number: str,
        action: str,
        data: Dict[str, Any] = None
    ):
        """Handle user actions that affect follow-up events"""
        try:
            if action == "purchase_completed":
                # Cancel all cart events for this user
                cancelled = await self.followup_service.cancel_user_cart_events(
                    user_phone=phone_number,
                    reason="user_purchased"
                )
                logger.info(f"Cancelled {cancelled} cart events due to purchase")
                
            elif action == "review_submitted":
                # Complete order review events
                user_events = await self.followup_service.get_user_events(
                    user_phone=phone_number,
                    event_type="order_placed",
                    status="active"
                )
                
                for event in user_events:
                    if data and event.get("event_data", {}).get("order_id") == data.get("order_id"):
                        await self.followup_service.complete_event(
                            event_id=event["event_id"],
                            reason="review_submitted"
                        )
                        
            elif action == "opt_out":
                # Cancel all active events for user
                for event_type in ["cart_item_added", "order_placed"]:
                    user_events = await self.followup_service.get_user_events(
                        user_phone=phone_number,
                        event_type=event_type,
                        status="active"
                    )
                    
                    for event in user_events:
                        await self.followup_service.cancel_event(
                            event_id=event["event_id"],
                            reason="user_opted_out"
                        )
                        
        except Exception as e:
            logger.error(f"Error handling user action: {e}")


# Celery task for running the scheduler
async def run_followup_scheduler():
    """Run the follow-up scheduler as a background task"""
    scheduler = FollowUpScheduler()
    
    try:
        await scheduler.start()
    except KeyboardInterrupt:
        logger.info("Scheduler interrupted")
    except Exception as e:
        logger.error(f"Scheduler error: {e}")
    finally:
        await scheduler.stop()


if __name__ == "__main__":
    # Run the scheduler directly
    asyncio.run(run_followup_scheduler())