# EnableX WhatsApp Integration Guide

This guide explains how to use EnableX for WhatsApp messaging instead of Twilio.

## Overview

EnableX is an alternative communication platform that provides WhatsApp Business API integration. This implementation includes all the performance optimizations from the Twilio version, including:

- Connection warming
- Performance tracking
- Message storage
- Media handling
- Payment webhook support

## Configuration

### Environment Variables

Add these to your `.env` file:

```bash
# EnableX Configuration
ENABLEX_APP_ID=your_app_id
ENABLEX_APP_KEY=your_app_key
ENABLEX_WHATSAPP_NUMBER=your_whatsapp_number

# Remove or comment out Twilio variables
# TWILIO_ACCOUNT_SID=...
# TWILIO_AUTH_TOKEN=...
# TWILIO_WHATSAPP_NUMBER=...
```

### Webhook URL Setup

1. Log into your EnableX dashboard
2. Navigate to WhatsApp configuration
3. Set your webhook URL to:
   ```
   https://your-domain.com/enablex/whatsapp/webhook
   ```

## Key Differences from Twilio

### 1. **Message Format**
- EnableX uses JSON format (not form data)
- Media is embedded in the message structure
- Authentication uses Basic Auth with App ID/Key

### 2. **Webhook Structure**
```json
{
  "messages": [
    {
      "from": "+1234567890",
      "type": "text",
      "text": {
        "body": "Hello"
      }
    }
  ]
}
```

### 3. **Media Handling**
- Media URLs require authentication
- Different structure for image/video/document messages
- Caption support for media messages

### 4. **API Endpoints**
- Send message: `https://api.enablex.io/whatsapp/v1/messages`
- Different payload structure for sending

## Running the EnableX Webhook

### Option 1: Replace Twilio Webhook
```bash
# Stop the Twilio webhook
# Then run the EnableX version
uvicorn src.webhook.enablex_webhook:app --host 0.0.0.0 --port 8000 --reload
```

### Option 2: Run Both Webhooks (Different Ports)
```bash
# Twilio webhook on port 8000
uvicorn src.webhook.twilio_webhook:app --host 0.0.0.0 --port 8000 --reload

# EnableX webhook on port 8001
uvicorn src.webhook.enablex_webhook:app --host 0.0.0.0 --port 8001 --reload
```

### Option 3: Use Environment Variable to Switch
Create a unified webhook that checks which provider to use based on environment variable.

## Testing

### 1. Health Check
```bash
curl http://localhost:8000/health
```

### 2. Test Webhook
```bash
curl -X POST http://localhost:8000/enablex/whatsapp/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{
      "from": "+1234567890",
      "type": "text",
      "id": "test123",
      "text": {
        "body": "Test message"
      }
    }]
  }'
```

## Performance Features

### Connection Warming
- Same warming functionality as Twilio version
- Pre-warms MCP and OpenAI connections
- Reduces first message latency

### Performance Tracking
- Tracks all stages of message processing
- Monitors connection reuse
- Logs detailed performance metrics

### Message Storage
- Stores all messages in MongoDB
- Tracks inbound/outbound messages
- Preserves media links

## Migration from Twilio

### 1. Update Environment Variables
```bash
# Comment out Twilio vars
# TWILIO_ACCOUNT_SID=...
# TWILIO_AUTH_TOKEN=...

# Add EnableX vars
ENABLEX_APP_ID=your_app_id
ENABLEX_APP_KEY=your_app_key
ENABLEX_WHATSAPP_NUMBER=+1234567890
```

### 2. Update Webhook URL in EnableX Dashboard
Point to your new webhook endpoint

### 3. Update Any Hardcoded References
Search for Twilio-specific code and update:
- Webhook URLs
- API endpoints
- Authentication methods

### 4. Test Thoroughly
- Test text messages
- Test media uploads
- Test virtual try-on flow
- Test payment flow

## Troubleshooting

### Authentication Errors
- Verify ENABLEX_APP_ID and ENABLEX_APP_KEY are correct
- Check Basic Auth header format
- Ensure credentials have WhatsApp API access

### Media Download Issues
- EnableX media URLs require authentication
- Check if media URL is accessible
- Verify auth headers are included

### Message Not Sending
- Check EnableX dashboard for errors
- Verify phone number format
- Check API response codes

### Webhook Not Receiving
- Verify webhook URL in EnableX dashboard
- Check for HTTPS requirement
- Test with ngrok for local development

## Monitoring

The EnableX webhook includes the same monitoring features:

1. **Performance Logs**
   - Check `logs/performance.log`
   - Same format as Twilio version

2. **Health Endpoint**
   - `/health` shows service status
   - Includes warming statistics

3. **Error Tracking**
   - Detailed error logs
   - Media operation tracking

## Best Practices

1. **Use HTTPS** - EnableX requires secure webhooks
2. **Handle Status Updates** - Process delivery/read receipts
3. **Rate Limiting** - Respect EnableX rate limits
4. **Error Handling** - Implement retries for failed messages
5. **Media Optimization** - Compress images before sending

## Support

For EnableX-specific issues:
- EnableX Documentation: https://www.enablex.io/developers/
- WhatsApp API Guide: https://www.enablex.io/developers/whatsapp-api/

For bot-specific issues:
- Check application logs
- Review performance metrics
- Test with the health endpoint