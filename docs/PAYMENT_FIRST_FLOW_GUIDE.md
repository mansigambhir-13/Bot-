# Payment-First Order Flow Implementation Guide

## Overview
The order flow has been updated to follow a payment-first approach:
1. Collect order details from user
2. Create Razorpay payment link
3. Send payment link to user
4. Wait for payment completion
5. Razorpay webhook places the actual order

## Key Changes

### 1. Bot Prompt Updates (`/src/core/prompts/clothing_bot_prompt.md`)

#### New Rules Added:
- Rule #8: **CRITICAL PAYMENT-FIRST RULE** - Never call place_order directly
- Rule #9: **CRITICAL ORDER FLOW** - Payment link must be created first
- Rule #10: **MINIMAL INPUT RULE** - Only ask for size, use session defaults

#### Tool Changes:
- `place_order` - Marked as "DO NOT CALL DIRECTLY - WEBHOOK ONLY"
- `create_payment_link_for_order` - Primary tool for initiating orders

### 2. Order Flow Sequence

#### OLD Flow (Order-First):
```
1. User selects item
2. Ask for details (name, address, size)
3. Place order → Get order_id
4. Create payment link for order_id
5. Send payment link
```

#### NEW Flow (Payment-First):
```
1. User selects item
2. Ask only for size (name/address from session)
3. Store pending order in session
4. Create payment link (with temp order ID)
5. Send payment link
6. User pays
7. Webhook receives payment confirmation
8. Webhook places actual order
9. User gets confirmation
```

### 3. Session Structure Updates

#### Pending Order Storage:
```json
{
  "pending_order": {
    "product_sku": "TSH001",
    "product_name": "Classic Cotton T-Shirt",
    "size": "M",
    "price": 29.99,
    "quantity": 1,
    "total_amount": 29.99,
    "customer_name": "Yathrath",  // From session defaults
    "delivery_address": "Delhi",   // From session defaults
    "temp_order_id": "TEMP_1234567890",
    "payment_status": "awaiting_link"
  }
}
```

### 4. MCP Server Updates

#### `create_payment_link_for_order` Changes:
- Now reads from `pending_order` instead of `last_order`
- Creates temporary order ID
- Returns full order data for Razorpay
- Updates session with payment tracking info

### 5. Webhook Flow

When Razorpay webhook receives payment confirmation:
1. Extract phone number from payment metadata
2. Retrieve pending_order from session
3. Call the order placement API with stored details
4. Update session with actual order_id
5. Send WhatsApp confirmation to user

## Example Conversation

```
User: "I want the blue shirt"
Bot: [Stores selected item in session]
Bot: "Great choice! Send me your photo to try it on."

User: [Uploads photo]
Bot: [Shows virtual try-on]
Bot: "Looking good! Want to order it?"

User: "Yes, medium size please"
Bot: [Stores pending order with size=M, name=Yathrath, address=Delhi]
Bot: [Creates payment link via Razorpay]
Bot: "Perfect! Here's your payment link: [link]. Complete payment to confirm!"

User: [Completes payment]
Webhook: [Receives payment confirmation]
Webhook: [Places order with API]
Webhook: [Sends confirmation via WhatsApp]
User: Receives: "Payment received! Order #12345 confirmed. Delivery in 3-5 days."
```

## Benefits

1. **Reduced Cart Abandonment**: Orders only created after payment
2. **Simpler User Experience**: Only asks for size
3. **Better Order Management**: No unpaid orders in system
4. **Automatic Confirmation**: Webhook handles order placement

## Testing

1. Test payment link creation:
```bash
python test_payment_first_flow.py
```

2. Test webhook order placement:
```bash
python test_razorpay_webhook.py
```

## Important Notes

1. The `place_order` tool should NEVER be called directly in conversations
2. Always store pending_order before creating payment link
3. Session defaults (name="Yathrath", address="Delhi") are temporary
4. Razorpay webhook must have access to Redis sessions
5. Payment link includes order details in metadata for webhook processing