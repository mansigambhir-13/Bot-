"""
Celery tasks for follow-up message processing
"""
from celery import Celery, Task
from celery.schedules import crontab
import logging
import asyncio
import os
from dotenv import load_dotenv
from src.services.followup_scheduler import FollowUpScheduler
from src.services.followup_service import FollowUpService

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)

# Create Celery app
app = Celery('followup_tasks')

# Configure Celery
app.config_from_object({
    'broker_url': os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    'result_backend': os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0'),
    'task_serializer': 'json',
    'accept_content': ['json'],
    'result_serializer': 'json',
    'timezone': 'UTC',
    'enable_utc': True,
    'task_track_started': True,
    'task_time_limit': 300,  # 5 minutes
    'task_soft_time_limit': 240,  # 4 minutes
    'worker_prefetch_multiplier': 1,
    'worker_max_tasks_per_child': 1000,
})

# Configure periodic tasks
app.conf.beat_schedule = {
    'check-followup-events': {
        'task': 'src.tasks.followup_tasks.check_and_send_followup_messages',
        'schedule': crontab(minute='*/30'),  # Run every 30 minutes
        'options': {
            'queue': 'followup_queue',
            'priority': 5,
        }
    },
    'cleanup-old-events': {
        'task': 'src.tasks.followup_tasks.cleanup_old_events',
        'schedule': crontab(hour=2, minute=0),  # Run daily at 2 AM
        'options': {
            'queue': 'followup_queue',
            'priority': 3,
        }
    },
}


class AsyncTask(Task):
    """Base task that properly handles async functions"""
    def run(self, *args, **kwargs):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.async_run(*args, **kwargs))
        finally:
            loop.close()


@app.task(base=AsyncTask, bind=True, name='src.tasks.followup_tasks.check_and_send_followup_messages')
async def check_and_send_followup_messages(self):
    """
    Periodic task to check and send due follow-up messages
    """
    logger.info("Starting follow-up message check task")
    
    scheduler = FollowUpScheduler()
    
    try:
        # Connect to services
        await scheduler.followup_service.connect()
        
        # Process due events
        await scheduler.process_due_events()
        
        logger.info("Follow-up message check completed successfully")
        
    except Exception as e:
        logger.error(f"Error in follow-up message check: {e}")
        raise
        
    finally:
        # Disconnect from services
        await scheduler.followup_service.disconnect()


@app.task(base=AsyncTask, bind=True, name='src.tasks.followup_tasks.handle_user_action')
async def handle_user_action(self, phone_number: str, action: str, data: dict = None):
    """
    Handle user actions that affect follow-up events
    
    Args:
        phone_number: User's phone number
        action: Action type (purchase_completed, review_submitted, opt_out)
        data: Additional action data
    """
    logger.info(f"Handling user action: {action} for {phone_number}")
    
    scheduler = FollowUpScheduler()
    
    try:
        # Connect to services
        await scheduler.followup_service.connect()
        
        # Handle the action
        await scheduler.handle_user_action(phone_number, action, data)
        
        logger.info(f"Successfully handled {action} for {phone_number}")
        
    except Exception as e:
        logger.error(f"Error handling user action: {e}")
        raise
        
    finally:
        # Disconnect from services
        await scheduler.followup_service.disconnect()


@app.task(base=AsyncTask, bind=True, name='src.tasks.followup_tasks.create_cart_followup')
async def create_cart_followup(self, phone_number: str, product: dict, cart_data: dict):
    """
    Create a follow-up event for cart abandonment
    
    Args:
        phone_number: User's phone number
        product: Product details
        cart_data: Cart information
    """
    logger.info(f"Creating cart follow-up for {phone_number}")
    
    service = FollowUpService()
    
    try:
        # Connect to service
        await service.connect()
        
        # Create event
        event = await service.create_cart_event(phone_number, product, cart_data)
        
        logger.info(f"Created cart follow-up event: {event['event_id']}")
        
        return event
        
    except Exception as e:
        logger.error(f"Error creating cart follow-up: {e}")
        raise
        
    finally:
        # Disconnect from service
        await service.disconnect()


@app.task(base=AsyncTask, bind=True, name='src.tasks.followup_tasks.create_order_followup')
async def create_order_followup(self, phone_number: str, order_data: dict):
    """
    Create a follow-up event for order review
    
    Args:
        phone_number: User's phone number
        order_data: Order details
    """
    logger.info(f"Creating order follow-up for {phone_number}")
    
    service = FollowUpService()
    
    try:
        # Connect to service
        await service.connect()
        
        # Create event
        event = await service.create_order_event(phone_number, order_data)
        
        logger.info(f"Created order follow-up event: {event['event_id']}")
        
        return event
        
    except Exception as e:
        logger.error(f"Error creating order follow-up: {e}")
        raise
        
    finally:
        # Disconnect from service
        await service.disconnect()


@app.task(base=AsyncTask, bind=True, name='src.tasks.followup_tasks.cleanup_old_events')
async def cleanup_old_events(self):
    """
    Clean up old completed/cancelled events (older than 30 days)
    """
    logger.info("Starting cleanup of old follow-up events")
    
    service = FollowUpService()
    
    try:
        # Connect to service
        await service.connect()
        
        from datetime import datetime, timezone, timedelta
        
        # Calculate cutoff date (30 days ago)
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)
        
        # Delete old events
        result = await service.collection.delete_many({
            "status": {"$in": ["completed", "cancelled"]},
            "last_updated": {"$lt": cutoff_date}
        })
        
        logger.info(f"Cleaned up {result.deleted_count} old follow-up events")
        
    except Exception as e:
        logger.error(f"Error cleaning up old events: {e}")
        raise
        
    finally:
        # Disconnect from service
        await service.disconnect()


@app.task(bind=True, name='src.tasks.followup_tasks.get_user_followup_status')
def get_user_followup_status(self, phone_number: str):
    """
    Get follow-up status for a user (sync task for easy integration)
    
    Args:
        phone_number: User's phone number
        
    Returns:
        Dictionary with user's follow-up event status
    """
    logger.info(f"Getting follow-up status for {phone_number}")
    
    async def _get_status():
        service = FollowUpService()
        
        try:
            await service.connect()
            
            # Get all user events
            events = await service.get_user_events(phone_number)
            
            # Categorize events
            active_cart_events = []
            active_order_events = []
            
            for event in events:
                if event['status'] == 'active':
                    if event['event_type'] == 'cart_item_added':
                        active_cart_events.append({
                            'event_id': event['event_id'],
                            'product': event['event_data']['product']['name'],
                            'next_message': event['next_message_due'].isoformat() if event.get('next_message_due') else None,
                            'messages_sent': len(event.get('messages_sent', []))
                        })
                    elif event['event_type'] == 'order_placed':
                        active_order_events.append({
                            'event_id': event['event_id'],
                            'order_id': event['event_data']['order_id'],
                            'next_message': event['next_message_due'].isoformat() if event.get('next_message_due') else None,
                            'messages_sent': len(event.get('messages_sent', []))
                        })
                        
            return {
                'phone_number': phone_number,
                'active_cart_reminders': len(active_cart_events),
                'active_order_followups': len(active_order_events),
                'cart_events': active_cart_events,
                'order_events': active_order_events,
                'total_active_events': len(active_cart_events) + len(active_order_events)
            }
            
        finally:
            await service.disconnect()
    
    # Run async function
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_get_status())
    finally:
        loop.close()


# Worker startup tasks
@app.task(bind=True, name='src.tasks.followup_tasks.initialize_followup_system')
def initialize_followup_system(self):
    """Initialize the follow-up system on worker startup"""
    logger.info("Initializing follow-up system")
    
    async def _initialize():
        service = FollowUpService()
        
        try:
            await service.connect()
            logger.info("Follow-up system initialized successfully")
        finally:
            await service.disconnect()
    
    # Run initialization
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(_initialize())
    finally:
        loop.close()


if __name__ == '__main__':
    # Run Celery worker
    app.worker_main(['worker', '--loglevel=info', '-Q', 'followup_queue'])