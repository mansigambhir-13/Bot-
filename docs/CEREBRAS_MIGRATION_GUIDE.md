# Cerebras Migration Guide

This guide explains how to migrate from Azure OpenAI to Cerebras for LLM processing in the clothing try-on bot.

## Overview

Cerebras offers high-performance LLM inference with their GPT-OSS-120B model, providing fast responses with lower latency than traditional providers. This implementation maintains all performance tracking and connection warming features.

## Key Changes

### 1. **LLM Provider**
- **Before**: Azure OpenAI (GPT-4.1/o4-mini)
- **After**: Cerebras (GPT-OSS-120B)

### 2. **Function Calling**
Since Cerebras doesn't support native function/tool calling, we've implemented a text-based approach:
- Tools are described in the system prompt
- The model responds with structured `<tool_use>` blocks
- These are parsed and executed as tool calls

### 3. **Performance Improvements**
- Faster inference times
- Lower latency
- Support for up to 65,536 completion tokens
- Configurable reasoning effort

## Migration Steps

### 1. Install Cerebras SDK
```bash
pip install cerebras-cloud-sdk
```

### 2. Update Environment Variables

Add these to your `.env` file:

```bash
# Cerebras Configuration
CEREBRAS_API_KEY=your_cerebras_api_key
CEREBRAS_MODEL=gpt-oss-120b
CEREBRAS_MAX_COMPLETION_TOKENS=65536
CEREBRAS_TEMPERATURE=1
CEREBRAS_TOP_P=1
CEREBRAS_REASONING_EFFORT=medium
USE_SHARED_CEREBRAS_CLIENT=true
CEREBRAS_POOL_SIZE=3

# Remove or comment out OpenAI settings
# AZURE_OPENAI_ENDPOINT=...
# OPENAI_API_KEY=...
# AZURE_OPENAI_DEPLOYMENT=...
```

### 3. Get Cerebras API Key

1. Sign up at https://cloud.cerebras.ai/
2. Navigate to API Keys section
3. Create a new API key
4. Add to your `.env` file

### 4. Test the Migration

```bash
# Restart the EnableX webhook
python scripts/start_bot_enablex.py

# Monitor the logs for Cerebras initialization
# You should see:
# "Cerebras manager initialized with warmed clients"
```

## Architecture Changes

### CerebrasManager
- Replaces `OpenAIManager`
- Manages connection pooling
- Provides OpenAI-compatible response format
- Handles streaming responses

### Tool Calling Format
When the model needs to use a tool, it responds with:
```
<tool_use>
tool_name: get_cloth_product
arguments: {"category": "shirts", "max_results": 5}
</tool_use>
```

Multiple tools can be called in one response:
```
<tool_use>
tool_name: get_cloth_product
arguments: {"category": "shirts"}
</tool_use>

<tool_use>
tool_name: virtual_tryon
arguments: {"cloth_id": "123", "user_image_url": "..."}
</tool_use>
```

## Performance Tracking

All performance tracking remains intact:
- LLM call timing
- Token usage estimation
- Tool execution tracking
- Connection reuse metrics

## Configuration Options

### Model Selection
```bash
CEREBRAS_MODEL=gpt-oss-120b  # Default
# Other options may be available
```

### Reasoning Effort
Controls the computational effort for reasoning:
- `low` - Quick responses with minimal reasoning (fastest)
- `medium` - Balanced reasoning and speed (default)
- `high` - More thorough reasoning (slower)

### Token Limits
```bash
CEREBRAS_MAX_COMPLETION_TOKENS=65536  # Maximum supported
# Adjust based on your needs
```

## Monitoring

Check the health endpoint for Cerebras status:
```bash
curl http://localhost:8000/health
```

Response includes:
```json
{
  "cerebras_stats": {
    "sync_requests": 0,
    "async_requests": 10,
    "pool_size": 3,
    "shared_enabled": true,
    "model": "gpt-oss-120b"
  }
}
```

## Troubleshooting

### API Key Issues
```
ValueError: CEREBRAS_API_KEY environment variable is required
```
**Solution**: Ensure `CEREBRAS_API_KEY` is set in your `.env` file

### Tool Calling Not Working
If tools aren't being called:
1. Check logs for "Cerebras doesn't support tool calling" warning
2. Verify tool descriptions are being added to system prompt
3. Check response parsing for `<tool_use>` blocks

### Performance Issues
1. Adjust `CEREBRAS_POOL_SIZE` for more concurrent connections
2. Lower `CEREBRAS_MAX_COMPLETION_TOKENS` if responses are too long
3. Adjust `CEREBRAS_REASONING_EFFORT` for faster responses

## Rollback Plan

To rollback to Azure OpenAI:
1. Comment out Cerebras variables in `.env`
2. Uncomment Azure OpenAI variables
3. Revert the code changes or use the OpenAI branch
4. Restart the services

## Benefits of Cerebras

1. **Speed**: Faster inference times
2. **Token Capacity**: Up to 65K completion tokens
3. **Cost**: Competitive pricing
4. **Reliability**: High availability
5. **Simplicity**: Straightforward API

## Limitations

1. **No Native Tool Calling**: Uses text-based workaround
2. **Different Response Format**: Streaming-first API
3. **Model Options**: Limited model selection compared to OpenAI

## Support

- Cerebras Documentation: https://docs.cerebras.ai/
- API Reference: https://cloud.cerebras.ai/docs/api
- Support: support@cerebras.ai