# Follow-Up Messaging System Guide

## Overview

The Follow-Up Messaging System is designed to increase user engagement and sales through automated, personalized messages for cart abandonment and post-purchase reviews.

## System Architecture

### Components

1. **FollowUpEvent Model** - MongoDB document model for tracking events
2. **FollowUpService** - Core business logic for event management
3. **FollowUpScheduler** - Background processor for sending messages
4. **Message Templates** - Personalized message generation
5. **Celery Tasks** - Asynchronous task processing
6. **Webhook Handler** - User response processing

## Message Flows

### Cart Abandonment Flow

```
User adds item to cart
    ↓
Create follow-up event
    ↓
2 hours: Gentle reminder → "Hi! You left something special in your cart"
    ↓
24 hours: Urgency message → "Hurry! Only a few pieces left"
    ↓
72 hours: Discount offer → "Get 10% OFF with code SAVE10"
    ↓
User purchases → Cancel remaining messages
```

### Order Review Flow

```
User completes order
    ↓
Create review event
    ↓
1 day: Delivery confirmation → "Your order is on its way!"
    ↓
7 days: Review request → "How are you loving your purchase?"
    ↓
14 days: Review reminder → "Share your feedback, earn rewards!"
    ↓
User submits review → Complete event
```

## Configuration

### Environment Variables

```bash
# Follow-up System Settings
FOLLOWUP_CHECK_INTERVAL=3600  # Check interval in seconds (default: 1 hour)
MAX_FOLLOWUP_MESSAGES_PER_DAY=1  # Max messages per user per day
WHATSAPP_WEBHOOK_URL=http://localhost:8000/whatsapp/webhook

# Celery Configuration
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### Message Schedule Configuration

Edit message schedules in `src/models/followup_event.py`:

```python
"followup_config": {
    "message_type": "cart_reminder",
    "schedule": [
        {"delay_hours": 2, "template": "cart_gentle_reminder"},
        {"delay_hours": 24, "template": "cart_urgency"},
        {"delay_hours": 72, "template": "cart_discount_offer"}
    ]
}
```

## User Response Handling

### Supported Commands

- **STOP** / **UNSUBSCRIBE** - Opt out of follow-up messages
- **CART** - View current cart
- **BUY** - Proceed to checkout
- **DISCOUNT** - Apply promotional discount
- **TRACK** - Track order status
- **REVIEW** - Submit product review
- **1-5 stars** - Quick rating submission

## Setup Instructions

### 1. Install Dependencies

```bash
pip install celery redis motor
```

### 2. Setup MongoDB Collections

```bash
python scripts/setup_followup_collections.py
```

### 3. Start Celery Workers

```bash
# Terminal 1: Worker for processing tasks
celery -A src.tasks.followup_tasks worker -Q followup_queue --loglevel=info

# Terminal 2: Beat scheduler for periodic tasks
celery -A src.tasks.followup_tasks beat --loglevel=info
```

### 4. Verify Setup

Check if follow-up events are being created:

```python
from src.services.followup_service import FollowUpService

service = FollowUpService()
await service.connect()
events = await service.get_due_events()
print(f"Found {len(events)} due events")
```

## Monitoring

### Check System Status

```python
# Get user's follow-up status
from src.tasks.followup_tasks import get_user_followup_status

status = get_user_followup_status("+919999999999")
print(status)
```

### View Logs

Follow-up system logs are written to:
- Console output (when running Celery)
- `clothing_tryon_server.log` (MCP server operations)

### MongoDB Queries

```javascript
// Find all active events
db.followup_events.find({status: "active"})

// Find due messages
db.followup_events.find({
    status: "active",
    next_message_due: {$lte: new Date()}
})

// User's events
db.followup_events.find({user_phone: "+919999999999"})
```

## Best Practices

### 1. Message Timing
- Respect quiet hours (10 PM - 9 AM)
- Space messages appropriately (2hr, 24hr, 72hr)
- Limit to 1 message per user per day

### 2. Personalization
- Use customer names when available
- Reference specific products
- Include contextual information (location, weather)

### 3. Call to Action
- Make CTAs clear and actionable
- Use simple reply keywords
- Provide value in each message

### 4. Performance
- Process messages in batches
- Use connection pooling
- Monitor processing times

## Troubleshooting

### Messages Not Sending

1. Check Celery workers are running
2. Verify MongoDB connection
3. Check quiet hours settings
4. Review user's daily message limit

### Events Not Creating

1. Verify MongoDB indexes exist
2. Check cart/order integration
3. Review error logs

### User Responses Not Working

1. Check webhook handler integration
2. Verify keyword matching
3. Review session data

## Analytics

Track key metrics:
- Cart abandonment recovery rate
- Review submission rate
- Opt-out rate
- Message engagement rate

Query examples:

```python
# Cart recovery rate
total_cart_events = await collection.count_documents({
    "event_type": "cart_item_added"
})
completed_purchases = await collection.count_documents({
    "event_type": "cart_item_added",
    "completion_reason": "user_purchased"
})
recovery_rate = (completed_purchases / total_cart_events) * 100

# Review submission rate
total_order_events = await collection.count_documents({
    "event_type": "order_placed"
})
submitted_reviews = await collection.count_documents({
    "event_type": "order_placed",
    "completion_reason": "review_submitted"
})
review_rate = (submitted_reviews / total_order_events) * 100
```

## Security Considerations

1. **Data Privacy**: Store minimal user data
2. **Rate Limiting**: Prevent message spam
3. **Opt-Out**: Honor user preferences immediately
4. **Validation**: Validate all user inputs

## Future Enhancements

1. **A/B Testing**: Test different message templates
2. **ML Optimization**: Optimize send times based on user behavior
3. **Multi-Channel**: Extend to email, SMS
4. **Advanced Segmentation**: Target based on user segments
5. **Dynamic Discounts**: Personalized discount amounts