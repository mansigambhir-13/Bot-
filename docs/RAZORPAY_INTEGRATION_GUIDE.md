# Razorpay MCP Server Integration Guide

This guide explains how to set up and use the Razorpay MCP server integration with the Clothing Try-On Bot.

## Overview

The Razorpay integration adds payment processing capabilities to your WhatsApp bot, allowing users to:
- Complete payments for their orders via Razorpay payment links
- Check payment status
- Receive payment confirmations via WhatsApp

## Architecture

The integration consists of:
1. **Razorpay MCP Server** - A Go-based MCP server that provides Razorpay API tools
2. **Multi-Server MCP Manager** - Manages connections to both Clothing and Razorpay servers
3. **Payment Service** - High-level wrapper for payment operations
4. **Webhook Handler** - Processes Razorpay payment events

## Setup Instructions

### 1. Install Dependencies

```bash
# Install Razorpay Python SDK
pip install razorpay==1.4.2
```

### 2. Configure Environment Variables

Add the following to your `.env` file:

```env
# Razorpay Configuration
RAZORPAY_KEY_ID=your_razorpay_key_id
RAZORPAY_KEY_SECRET=your_razorpay_key_secret
RAZORPAY_WEBHOOK_SECRET=your_webhook_secret
RAZORPAY_CALLBACK_URL=https://your-domain.com/payment/callback
RAZORPAY_WEBHOOK_PORT=8001
```

### 3. Build Razorpay MCP Server Docker Image

```bash
# Build the Docker image
python scripts/build_razorpay_docker.py

# Or manually:
cd src/mcp/razorpay-mcp-server
docker build -t razorpay-mcp-server:latest .
```

### 4. Start the Servers

#### Option 1: Using Scripts (Recommended)

```bash
# Terminal 1: Start the main bot
python scripts/start_bot.py

# Terminal 2: Start Razorpay webhook handler
python src/webhook/razorpay_webhook.py
```

#### Option 2: Manual Startup

```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Celery workers
celery -A tasks worker --loglevel=info

# Terminal 3: Start FastAPI webhook
uvicorn fastapi_twilio_webhook:app --host 0.0.0.0 --port 8000

# Terminal 4: Start Razorpay webhook
python src/webhook/razorpay_webhook.py
```

## How It Works

### Payment Flow

1. **Order Creation**: When user confirms order, the bot calls `place_order`
2. **Payment Link Generation**: 
   - Bot calls `create_payment_link_for_order` on Clothing server
   - This triggers Razorpay's `create_payment_link` tool
   - Payment link is stored in session
3. **Payment Processing**: User clicks link and completes payment
4. **Webhook Notification**: Razorpay sends webhook to confirm payment
5. **Status Update**: Bot updates order status and notifies user

### MCP Server Communication

```
WhatsApp User
     ↓
Twilio Webhook
     ↓
MCP Client
     ↓
Server Manager
   ↙     ↘
Clothing   Razorpay
Server     Server
```

## Available Tools

### Clothing Server Tools
- `get_cloth_product` - Fetch clothing catalog
- `virtual_tryon` - Process virtual try-on
- `place_order` - Create order
- `create_payment_link_for_order` - Prepare order for payment
- `update_payment_status` - Update payment information

### Razorpay Server Tools
- `create_payment_link` - Create Razorpay payment link
- `fetch_payment_link` - Get payment link status
- `fetch_payment` - Get payment details
- `create_refund` - Process refunds
- `send_payment_link` - Resend payment link

## Testing

### Test Payment Integration

```python
# Test script to verify Razorpay integration
import asyncio
from src.mcp.clothing_mcp_client import ClothingMCPClient

async def test_payment():
    client = ClothingMCPClient()
    await client.initialize()
    
    # Test Razorpay tool availability
    tools = client.server_manager.get_server_status()
    print(f"Connected servers: {tools['connected_servers']}")
    
    # Test payment link creation
    result = await client.server_manager.call_tool(
        "create_payment_link",
        {
            "amount": 10000,  # ₹100 in paise
            "currency": "INR",
            "description": "Test Payment"
        }
    )
    print(f"Payment link: {result}")

asyncio.run(test_payment())
```

### Test Webhook

```bash
# Send test webhook
curl -X POST http://localhost:8001/webhooks/razorpay \
  -H "Content-Type: application/json" \
  -d '{
    "event": "payment.captured",
    "payload": {
      "payment": {
        "entity": {
          "id": "pay_test123",
          "amount": 50000,
          "status": "captured",
          "notes": {
            "order_id": "ORD123"
          }
        }
      }
    }
  }'
```

## Troubleshooting

### Common Issues

1. **Docker not found**
   - Install Docker Desktop
   - Ensure Docker daemon is running

2. **Razorpay server not connecting**
   - Check environment variables
   - Verify Docker image exists: `docker images razorpay-mcp-server`
   - Check server logs: `docker logs razorpay-mcp-server`

3. **Payment links not working**
   - Verify Razorpay API credentials
   - Check webhook URL configuration in Razorpay dashboard
   - Ensure webhook secret matches

### Debug Commands

```bash
# Check if Razorpay server is running
docker ps | grep razorpay

# View Razorpay server logs
docker logs razorpay-mcp-server

# Test Razorpay API directly
curl -u your_key_id:your_key_secret \
  https://api.razorpay.com/v1/payment_links

# Check Redis for payment data
redis-cli
> keys payment:*
> get payment:pay_123
```

## Production Deployment

1. **Set up webhook URL**: Configure `https://your-domain.com/webhooks/razorpay` in Razorpay dashboard
2. **Enable webhook events**: Select payment.captured, payment.failed events
3. **Configure SSL**: Ensure webhook endpoint has valid SSL certificate
4. **Set webhook secret**: Generate and configure webhook secret for signature verification

## Security Considerations

- Always verify webhook signatures in production
- Store API credentials securely (use environment variables)
- Implement rate limiting on webhook endpoints
- Log all payment events for audit trail
- Use HTTPS for all communication

## Support

For issues or questions:
- Check logs in `clothing_tryon_server.log`
- Review webhook handler logs
- Verify Razorpay dashboard for payment status
- Contact Razorpay support for API issues