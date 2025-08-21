# EnableX WhatsApp Webhook Documentation

## Overview

This documentation covers the EnableX WhatsApp webhook implementation for the Beauty Bot system, including message processing, image handling, and authentication.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Setup and Configuration](#setup-and-configuration)
3. [Webhook Endpoints](#webhook-endpoints)
4. [Message Processing](#message-processing)
5. [Image Handling](#image-handling)
6. [Authentication](#authentication)
7. [Logging and Debugging](#logging-and-debugging)
8. [API Reference](#api-reference)
9. [Troubleshooting](#troubleshooting)

## Architecture Overview

The EnableX webhook system consists of several key components:

- **FastAPI Application** (`enablex_webhook.py`): Main webhook server
- **Token Manager** (`enablex_token.py`): Handles Bearer token generation
- **Beauty Bot Integration**: Processes beauty consultations and recommendations
- **Message Queue**: Background processing using FastAPI BackgroundTasks

### Flow Diagram

```
WhatsApp User → EnableX Platform → Webhook Server → Beauty Bot → Response → EnableX → WhatsApp User
```

## Setup and Configuration

### Environment Variables

Create a `.env` file with the following variables:

```bash
# EnableX Credentials
ENABLEX_APP_ID=your_app_id_here
ENABLEX_APP_KEY=your_app_key_here
ENABLEX_WHATSAPP_NUMBER=your_whatsapp_business_number

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key
MODEL_NAME=gpt-3.5-turbo

# Other configurations
PYTHON_ENV=production
LOG_LEVEL=INFO
```

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Required packages:
# - fastapi
# - uvicorn
# - httpx
# - structlog
# - python-dotenv
# - Pillow (for image processing)
```

### Running the Server

```bash
# Development mode
uvicorn enablex_webhook:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn enablex_webhook:app --host 0.0.0.0 --port 8000 --workers 4
```

## Webhook Endpoints

### Main Webhook Endpoint

**POST** `/enablex/whatsapp/webhook`

Receives all WhatsApp messages and status updates from EnableX.

#### Request Headers
- `Content-Type: application/json`
- Various EnableX headers for verification

#### Request Body Structure

**For Incoming Messages:**
```json
{
  "contacts": [
    {
      "profile": {
        "name": "User Name"
      },
      "wa_id": "918810757656"
    }
  ],
  "messages": [
    {
      "from": "918810757656",
      "id": "wamid.HBgMOTE4ODEwNzU3NjU2FQIAEhgWM0VCMDA...",
      "timestamp": "1754637173",
      "type": "text|image|video|document",
      "text": {
        "body": "Message content"
      },
      "image": {
        "mime_type": "image/jpeg",
        "sha256": "hash_value",
        "fileLink": "https://rcmmedia.instaalerts.zone/..."
      }
    }
  ],
  "business_phone": "919599425455"
}
```

**For Status Updates:**
```json
{
  "statuses": [
    {
      "id": "message_id",
      "status": "sent|delivered|read|failed",
      "timestamp": "1754637186000",
      "recipient_id": "918810757656",
      "conversation": {
        "id": "conversation_id",
        "origin": {
          "type": "service"
        }
      }
    }
  ],
  "business_phone": "919599425455"
}
```

### Health Check Endpoint

**GET** `/health`

Returns the current status of the webhook server and Beauty Bot.

#### Response
```json
{
  "status": "healthy",
  "beauty_bot": true,
  "llm_available": true,
  "active_sessions": 5,
  "users_count": 100,
  "products_count": 19
}
```

## Message Processing

### Text Message Flow

1. **Webhook receives message** with request ID for tracking
2. **User authentication** via Beauty Bot
3. **Session management** - Creates or retrieves user session
4. **Message processing** in background task
5. **Beauty Bot analysis** using OpenAI
6. **Response generation** with product recommendations
7. **Message sending** via EnableX API

### Message Types Supported

- **Text Messages**: Direct beauty queries and consultations
- **Image Messages**: Selfies for face analysis, product images
- **Status Updates**: Delivery confirmations

### Background Processing

Messages are processed asynchronously using FastAPI's BackgroundTasks:

```python
background_tasks.add_task(
    process_beauty_message,
    from_number=from_number,
    message_body=message_body,
    media_urls=media_urls,
    message_id=message_id,
    request_id=request_id
)
```

## Image Handling

### Image Download Process

1. **Extract fileLink** from the image message
2. **Call EnableX get-media API** with proper authentication
3. **Handle response** (direct image or JSON with URL/base64)
4. **Save to temporary file** for processing
5. **Pass to Beauty Bot** for analysis
6. **Clean up** temporary files

### EnableX Get-Media API

**Endpoint:** `https://api.enablex.io/whatsapp/v1/get-media`  
**Method:** GET  
**Authentication:** Basic Auth (base64 encoded app_id:app_key)

**Request:**
```json
{
  "fileLink": "https://rcmmedia.instaalerts.zone/services/media/download?filedata=..."
}
```

**Response Types:**
1. Direct image binary data
2. JSON with base64 encoded image
3. JSON with media URL for download
4. Error response

### Image Processing Code

```python
async def download_media(url: str) -> Optional[bytes]:
    """Download media from EnableX URL using get-media API"""
    
    # Create Basic auth header
    auth_string = f"{app_id}:{app_key}"
    auth_bytes = auth_string.encode('utf-8')
    auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
    
    headers = {
        "Authorization": f"Basic {auth_b64}",
        "Content-Type": "application/json"
    }
    
    # Call get-media API
    response = await client.request(
        method="GET",
        url="https://api.enablex.io/whatsapp/v1/get-media",
        json={"fileLink": url},
        headers=headers
    )
    
    # Handle various response formats
    # ... (see implementation for details)
```

## Authentication

### Basic Authentication

Used for most EnableX APIs including get-media:

```python
auth_string = f"{app_id}:{app_key}"
auth_bytes = auth_string.encode('utf-8')
auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')

headers = {
    "Authorization": f"Basic {auth_b64}"
}
```

### Bearer Token Authentication

For APIs that require Bearer tokens:

1. **Generate Token** using `/whatsapp/v1/token` endpoint
2. **Token Validity**: 60 minutes
3. **Auto-refresh**: Token manager handles expiry

**Token Generation:**
```python
# POST https://api.enablex.io/whatsapp/v1/token
{
    "app_id": "your_app_id",
    "app_key": "your_app_key"
}

# Response
{
    "token": "bearer_token_string",
    "expiry": 1234567890  # Unix timestamp
}
```

## Logging and Debugging

### Comprehensive Request Logging

The webhook logs complete request details:

```
========== WEBHOOK REQUEST RECEIVED ==========
- Request headers
- Raw body preview
- Complete JSON payload (pretty-printed)
- Payload structure analysis
- Individual message details
- Image data structure
========== WEBHOOK REQUEST COMPLETED ==========
```

### Log Levels

- **INFO**: Normal operations, API calls, responses
- **WARNING**: Non-critical issues, fallbacks
- **ERROR**: Failures, exceptions, API errors
- **DEBUG**: Detailed data, authentication info

### Structured Logging

Using structlog for better log analysis:

```python
logger.info("Processing message",
    request_id=request_id,
    from_number=from_number,
    message_type=message_type,
    has_media=bool(media_urls))
```

## API Reference

### EnableX WhatsApp APIs

#### Send Message
**POST** `https://api.enablex.io/whatsapp/v1/messages`

```json
{
    "to": "recipient_number",
    "from": "business_number",
    "type": "text",
    "text": {
        "body": "Message content"
    }
}
```

#### Get Media
**GET** `https://api.enablex.io/whatsapp/v1/get-media`

```json
{
    "fileLink": "media_url"
}
```

#### Generate Token
**POST** `https://api.enablex.io/whatsapp/v1/token`

```json
{
    "app_id": "your_app_id",
    "app_key": "your_app_key"
}
```

## Troubleshooting

### Common Issues

#### 1. Invalid Token Error
**Problem**: Get-media API returns `{"message": "Invalid Token!"}`

**Solution**: 
- Verify app_id and app_key are correct
- Check Basic auth header format
- Ensure credentials are active

#### 2. Image Download Failures
**Problem**: Cannot download images from rcmmedia URLs

**Solutions**:
- Check authentication method
- Verify fileLink format
- Check API response logs
- Try direct download as fallback

#### 3. Webhook Not Receiving Messages
**Problem**: EnableX not sending webhooks

**Solutions**:
- Verify webhook URL in EnableX dashboard
- Check HTTPS and public accessibility
- Verify ngrok tunnel (if using)
- Check EnableX webhook logs

#### 4. Message Sending Failures
**Problem**: Cannot send messages back to users

**Solutions**:
- Verify WhatsApp number format (with country code)
- Check EnableX account balance
- Verify message template approval (if using templates)
- Check API response for specific errors

### Debug Commands

```bash
# Test webhook locally
curl -X POST http://localhost:8000/enablex/whatsapp/webhook \
  -H "Content-Type: application/json" \
  -d @test_webhook_payload.json

# Check health
curl http://localhost:8000/health

# Test token generation
python enablex_token.py

# View logs with specific request ID
grep "req_12345" app.log
```

### Log Analysis

To track a specific message:
1. Find the request_id in the initial webhook log
2. Search all logs for that request_id
3. Follow the processing flow from receipt to response

### Performance Monitoring

- Monitor webhook response times (should be < 1s)
- Track background task completion times
- Monitor failed image downloads
- Check session memory usage

## Best Practices

1. **Always use request IDs** for tracking messages through the system
2. **Implement proper error handling** with user-friendly messages
3. **Clean up temporary files** after processing
4. **Use background tasks** for time-consuming operations
5. **Log important operations** with structured data
6. **Handle authentication failures** gracefully
7. **Implement rate limiting** if needed
8. **Monitor webhook health** regularly

## Security Considerations

1. **Never log sensitive data** (full auth tokens, user personal info)
2. **Validate webhook signatures** (if EnableX provides them)
3. **Use HTTPS** for all communications
4. **Rotate credentials** regularly
5. **Implement request validation** to prevent abuse
6. **Store credentials in environment variables**, never in code

## Webhook Response Requirements

EnableX expects:
- **HTTP 200 OK** status for successful processing
- **Quick response** (< 5 seconds recommended)
- **JSON response** with status field

```json
{
    "status": "success"
}
```

## Version History

- **v1.0** - Initial implementation with text support
- **v1.1** - Added image handling via get-media API
- **v1.2** - Improved authentication and error handling
- **v1.3** - Enhanced logging for debugging

---

For additional support or questions, refer to:
- [EnableX WhatsApp API Documentation](https://www.enablex.io/developers/whatsapp-api/)
- Internal Beauty Bot documentation
- System logs for debugging