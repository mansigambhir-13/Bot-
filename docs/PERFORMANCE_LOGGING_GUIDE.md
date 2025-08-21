# Performance Logging Guide

## Overview

The clothing try-on bot includes comprehensive performance logging to track and analyze the processing time, resource usage, and costs of each message processed through the system.

## Key Metrics Tracked

### 1. **Request-Level Metrics**
- **Request ID**: Unique identifier for each request
- **Total Processing Time**: End-to-end time from webhook receipt to response delivery
- **Total LLM Calls**: Number of times the LLM API was called
- **Total Tool Calls**: Number of tools executed
- **Total Tokens Used**: Sum of all prompt and completion tokens
- **Estimated Cost**: Based on token usage

### 2. **Stage-Level Metrics**

#### Webhook Processing
- Twilio signature validation time
- Media download time and count
- S3 upload time for user images

#### Session Operations
- Redis session retrieval time
- Session update operations and timing
- Conversation history management

#### LLM Processing
- Number of API calls per request
- Token usage per call (prompt + completion)
- Tool calls generated per LLM response
- Processing time per call

#### Tool Execution
- Tool name and server (clothing, razorpay)
- Execution time per tool
- Success/failure status
- Result size in bytes
- Media URL generation tracking

#### Response Delivery
- Message formatting time
- WhatsApp API send time
- Number of messages sent
- Media attachment handling

## Performance Log Structure

```json
{
  "request_id": "req_abc123",
  "timestamp": "2024-01-15T10:30:45.123456Z",
  "phone_number_hash": "sha256_hash",
  "message_content_preview": "show me blue shirts",
  "has_media": false,
  "media_count": 0,
  
  "performance_summary": {
    "total_processing_time_ms": 3456,
    "total_llm_calls": 2,
    "total_tool_calls": 3,
    "total_tokens_used": 2146,
    "total_cost_estimate_usd": 0.0215
  },
  
  "stage_timings": {
    "webhook_processing": {
      "validation_time_ms": 15,
      "media_downloads": [],
      "total_time_ms": 50
    },
    "session_operations": {
      "initial_retrieval_time_ms": 23,
      "updates": [
        {"operation": "get_session", "time_ms": 23},
        {"operation": "add_text_to_history", "time_ms": 12}
      ],
      "total_session_time_ms": 35
    },
    "llm_processing": {
      "total_calls": 2,
      "total_time_ms": 2400,
      "calls": [
        {
          "call_number": 1,
          "model": "o4-mini",
          "processing_time_ms": 1200,
          "prompt_tokens": 1234,
          "completion_tokens": 456,
          "tool_calls_requested": ["get_cloth_product"],
          "tool_count": 1
        }
      ]
    },
    "tool_executions": {
      "total_tools": 3,
      "total_time_ms": 850,
      "executions": [
        {
          "sequence": 1,
          "tool_name": "get_cloth_product",
          "server": "clothing",
          "execution_time_ms": 345,
          "success": true
        }
      ]
    },
    "response_delivery": {
      "formatting_time_ms": 12,
      "messages_sent": 1,
      "whatsapp_sends": [
        {
          "message_type": "text",
          "size_bytes": 234,
          "send_time_ms": 123
        }
      ],
      "total_time_ms": 135
    }
  }
}
```

## Using the Performance Logger

### 1. Automatic Tracking

Performance tracking is automatically enabled for all messages processed through the webhook. No additional configuration is required.

### 2. Accessing Performance Data

Performance data is logged through the standard logging system with the tag "Request performance summary".

### 3. Analyzing Performance

Use the provided analysis script to generate reports:

```bash
# Analyze performance logs
python scripts/analyze_performance.py --log-file logs/performance.log

# Output as JSON
python scripts/analyze_performance.py --log-file logs/performance.log --output json
```

### 4. Performance Report

The analysis script generates a comprehensive report including:

- **Overall Performance Metrics**
  - Processing time statistics (mean, median, P90, P99)
  - LLM and tool call frequency
  - Token usage and cost analysis

- **Stage Performance Breakdown**
  - Time spent in each processing stage
  - Identification of bottlenecks

- **Tool Performance Analysis**
  - Execution times per tool
  - Success rates
  - Most frequently used tools

- **Performance Bottlenecks**
  - Stages consuming >30% of total time
  - Recommendations for optimization

## Example Analysis Output

```
PERFORMANCE ANALYSIS REPORT
================================================================================

Total Requests Analyzed: 150
Date Range: 2024-01-15T00:00:00Z to 2024-01-15T23:59:59Z
Message Types: Text=100, Media=30, Mixed=20

----------------------------------------
OVERALL PERFORMANCE METRICS
----------------------------------------

Total Processing Time (ms):
  Mean: 3456.78
  Median: 3200.00
  P90: 5600.00
  P99: 8900.00
  Min: 1200.00
  Max: 12000.00

LLM Calls per Request:
  Mean: 2.34
  Median: 2.00
  P90: 4.00
  P99: 5.00

Tool Calls per Request:
  Mean: 3.56
  Median: 3.00
  P90: 6.00
  P99: 8.00

Cost per Request (USD):
  Mean: 0.0234
  Median: 0.0210
  Total Cost: $3.51

----------------------------------------
TOOL PERFORMANCE ANALYSIS
----------------------------------------

get_cloth_product:
  Total Calls: 423
  Success Rate: 99.5%
  Avg Result Size: 2456 bytes
  Execution Time (ms):
    Mean: 345.67
    P90: 456.00
    P99: 789.00

virtual_tryon:
  Total Calls: 87
  Success Rate: 94.3%
  Avg Result Size: 156789 bytes
  Execution Time (ms):
    Mean: 8456.23
    P90: 9800.00
    P99: 11200.00

----------------------------------------
PERFORMANCE BOTTLENECKS
----------------------------------------

Tool Execution:
  Average Time: 3890.45ms
  Percentage of Total: 68.5%

LLM Processing:
  Average Time: 1245.67ms
  Percentage of Total: 21.9%
```

## Performance Optimization Tips

Based on the performance tracking data, here are common optimization opportunities:

1. **Cache Frequently Accessed Data**
   - Session data that doesn't change often
   - Product catalog information

2. **Optimize Tool Execution**
   - Batch similar tool calls when possible
   - Implement timeout handling for slow tools

3. **Reduce LLM Calls**
   - Use more specific prompts to reduce iterations
   - Cache common query patterns

4. **Optimize Media Handling**
   - Compress images before upload
   - Use CDN for frequently accessed media

5. **Monitor Cost Trends**
   - Track token usage patterns
   - Identify expensive query types

## Troubleshooting

### Missing Performance Logs
- Ensure the performance logger module is imported correctly
- Check that request IDs are being generated and passed through the system

### Incomplete Metrics
- Verify all stages are properly tracked with context managers
- Ensure error handling doesn't skip metric collection

### High Processing Times
- Use the bottleneck analysis to identify slow stages
- Check external API response times
- Monitor Redis and database query performance