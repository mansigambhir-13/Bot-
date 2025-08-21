# Connection Warming Guide

This guide explains the connection warming feature implemented to reduce cold start latencies in the clothing try-on bot.

## Overview

Connection warming pre-initializes and maintains warm connections to external services (MCP servers and OpenAI) to eliminate cold start delays. This can reduce first-request latency from 16+ seconds to under 3 seconds.

## Features

### 1. **Pre-warmed Connections**
- MCP connections initialized on startup
- OpenAI clients warmed with test requests
- Configurable number of warm connections

### 2. **Keep-Alive Mechanism**
- Periodic pings to prevent connection timeouts
- Configurable interval (default: 30 seconds)
- Automatic error recovery

### 3. **Shared Client Pool**
- OpenAI clients pooled and shared across requests
- Round-robin load balancing
- Reduces memory usage and initialization overhead

### 4. **Monitoring & Observability**
- Real-time statistics via health endpoint
- Connection age and usage tracking
- Error tracking and alerting

## Configuration

Add these environment variables to your `.env` file:

```bash
# Connection Warming
ENABLE_CONNECTION_WARMING=true      # Enable/disable warming
WARM_CONNECTION_COUNT=2              # Number of connections to pre-warm
KEEP_ALIVE_INTERVAL=30              # Seconds between keep-alive pings

# OpenAI Manager
USE_SHARED_OPENAI_CLIENT=true       # Use shared client pool
OPENAI_POOL_SIZE=3                  # Number of OpenAI clients in pool
```

## Architecture

### Components

1. **ConnectionWarmer** (`src/core/connection_warmer.py`)
   - Manages warming lifecycle
   - Sends keep-alive pings
   - Tracks warming statistics

2. **OpenAIManager** (`src/core/openai_manager.py`)
   - Maintains pool of OpenAI clients
   - Provides round-robin access
   - Tracks usage statistics

3. **Enhanced MCP Pool** (`src/mcp/mcp_client_pool.py`)
   - Pre-warms connections on startup
   - Tracks connection metrics
   - Supports warmed connection acquisition

4. **Webhook Integration** (`src/webhook/twilio_webhook.py`)
   - Initializes warming on startup
   - Graceful shutdown handling
   - Health endpoint with statistics

### Flow Diagram

```
Startup:
├── Initialize Services (MongoDB, Redis)
├── Create OpenAI Manager
│   └── Initialize client pool
├── Create MCP Pool
│   └── Pre-warm N connections
├── Start Connection Warmer
│   ├── Warm OpenAI clients
│   ├── Warm MCP connections
│   └── Start keep-alive loop
└── Ready to serve requests

Request Processing:
├── Receive WhatsApp message
├── Get warmed MCP connection (instant)
├── Use shared OpenAI client (instant)
├── Process with LLM
└── Return response
```

## Performance Impact

### Before Warming:
- First request: 16-20 seconds
- Cold MCP connection: 4-5 seconds
- Cold OpenAI call: 10-12 seconds
- Subsequent requests: 2-3 seconds

### After Warming:
- First request: 2-3 seconds (85% improvement)
- MCP connection: instant (from pool)
- OpenAI call: 1-2 seconds (pre-warmed)
- Consistent sub-3s responses

## Monitoring

### 1. Health Endpoint
```bash
curl http://localhost:8000/health
```

Returns:
```json
{
  "status": "healthy",
  "services": {
    "mongodb": true,
    "redis": true,
    "mcp_pool": true,
    "openai_manager": true,
    "connection_warmer": true
  },
  "warming_stats": {
    "enabled": true,
    "stats": {
      "mcp_connections_warmed": 2,
      "openai_warmed": true,
      "last_keep_alive": "2024-01-15T10:30:45",
      "errors": []
    },
    "config": {
      "warm_count": 2,
      "keep_alive_interval": 30
    }
  },
  "mcp_pool_stats": {
    "total_connections": 2,
    "in_use": 0,
    "available": 2,
    "connection_details": {
      "_warm_0": {
        "age_seconds": 145.2,
        "request_count": 5,
        "in_use": false
      }
    }
  },
  "openai_stats": {
    "sync_requests": 0,
    "async_requests": 15,
    "pool_size": 3,
    "shared_enabled": true
  }
}
```

### 2. Test Script
```bash
# Run warming tests
python tests/test_connection_warming.py

# Monitor in real-time
python tests/test_connection_warming.py monitor
```

### 3. Production Monitoring
```bash
# Single status check
python scripts/monitor_warming_stats.py --once

# Continuous monitoring
python scripts/monitor_warming_stats.py

# Custom interval
python scripts/monitor_warming_stats.py --interval 5
```

## Troubleshooting

### Issue: Connections not warming
1. Check environment variables are set
2. Verify services are accessible
3. Check logs for warming errors
4. Use monitoring script to diagnose

### Issue: High memory usage
1. Reduce `WARM_CONNECTION_COUNT`
2. Reduce `OPENAI_POOL_SIZE`
3. Disable with `ENABLE_CONNECTION_WARMING=false`

### Issue: Keep-alive failures
1. Check network connectivity
2. Verify API credentials
3. Increase `KEEP_ALIVE_INTERVAL`
4. Check service rate limits

## Best Practices

1. **Production Settings**:
   ```bash
   ENABLE_CONNECTION_WARMING=true
   WARM_CONNECTION_COUNT=2-3
   KEEP_ALIVE_INTERVAL=30-60
   OPENAI_POOL_SIZE=3-5
   ```

2. **Development Settings**:
   ```bash
   ENABLE_CONNECTION_WARMING=false  # Faster startup
   USE_SHARED_OPENAI_CLIENT=false   # Easier debugging
   ```

3. **Monitoring**:
   - Set up alerts for warming failures
   - Monitor connection age and reuse
   - Track first-request latencies
   - Review error logs regularly

## Limitations

1. **Memory Usage**: Each warmed connection uses memory
2. **Startup Time**: Warming adds 3-5s to startup
3. **Cost**: Keep-alive pings use API quota (minimal)
4. **Complexity**: More components to monitor

## Future Enhancements

1. **Dynamic Scaling**: Adjust pool size based on load
2. **Predictive Warming**: Warm connections before peak times
3. **Circuit Breaker**: Disable warming on repeated failures
4. **Multi-region**: Warm connections to multiple regions
5. **Metrics Export**: Prometheus/Grafana integration