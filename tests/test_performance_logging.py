#!/usr/bin/env python3
"""
Test Performance Logging
Tests the performance logging functionality
"""

import asyncio
import json
import time
from datetime import datetime
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.performance_logger import (
    PerformanceTracker,
    create_tracker,
    get_tracker,
    remove_tracker,
    StageType,
    track_operation,
    async_track_operation
)


async def test_basic_tracking():
    """Test basic performance tracking functionality"""
    print("\n=== Testing Basic Performance Tracking ===")
    
    # Create a tracker
    request_id = "test_req_001"
    phone_number = "+1234567890"
    
    tracker = create_tracker(request_id, phone_number)
    print(f"Created tracker with ID: {request_id}")
    
    # Set request metadata
    tracker.set_request_metadata(
        message_content="Show me blue shirts",
        has_media=False,
        media_count=0
    )
    
    # Test stage timing
    with tracker.time_stage(StageType.WEBHOOK_PROCESSING):
        print("Processing webhook...")
        time.sleep(0.1)  # Simulate processing
        tracker.stage_timings["webhook_processing"]["validation_time_ms"] = 15
    
    # Test async stage timing
    async with tracker.async_time_stage(StageType.SESSION_OPERATIONS):
        print("Processing session operations...")
        await asyncio.sleep(0.05)
        tracker.track_session_operation("get_session", 23)
        tracker.track_session_operation("update_session", 18)
    
    # Test LLM tracking
    async with tracker.async_time_stage(StageType.LLM_PROCESSING):
        print("Processing LLM calls...")
        
        # First LLM call
        llm_call = tracker.start_llm_call("o4-mini")
        await asyncio.sleep(0.2)  # Simulate API call
        tracker.complete_llm_call(
            prompt_tokens=1234,
            completion_tokens=456,
            tool_calls=["get_cloth_product", "get_session_info"]
        )
        
        # Second LLM call
        llm_call = tracker.start_llm_call("o4-mini")
        await asyncio.sleep(0.15)
        tracker.complete_llm_call(
            prompt_tokens=1856,
            completion_tokens=234,
            tool_calls=["virtual_tryon"]
        )
    
    # Test tool execution tracking
    async with tracker.async_time_stage(StageType.TOOL_EXECUTION):
        print("Executing tools...")
        
        # Tool 1: get_cloth_product
        tool_exec = tracker.start_tool_execution("get_cloth_product", "clothing", {"category": "shirts"})
        await asyncio.sleep(0.05)
        tracker.complete_tool_execution(
            result={"items": ["shirt1", "shirt2"]},
            success=True
        )
        
        # Tool 2: virtual_tryon
        tool_exec = tracker.start_tool_execution("virtual_tryon", "clothing", {"product_sku": "SHIRT001"})
        await asyncio.sleep(0.3)
        tracker.complete_tool_execution(
            result={"success": True, "generated_image_url": "https://example.com/tryon.jpg"},
            success=True,
            media_url_generated=True
        )
    
    # Test response delivery tracking
    async with tracker.async_time_stage(StageType.RESPONSE_DELIVERY):
        print("Delivering response...")
        tracker.stage_timings["response_delivery"]["formatting_time_ms"] = 12
        
        # Track WhatsApp sends
        tracker.track_whatsapp_send("text", 234, 123)
        await asyncio.sleep(0.05)
        tracker.track_whatsapp_send("media", 45, 234, "https://example.com/tryon.jpg")
    
    # Get and print performance summary
    summary = tracker.get_performance_summary()
    
    print("\n=== Performance Summary ===")
    print(json.dumps(summary, indent=2))
    
    # Log performance
    tracker.log_performance()
    
    # Clean up
    remove_tracker(request_id)
    print("\nTest completed successfully!")


async def test_error_handling():
    """Test performance tracking with errors"""
    print("\n=== Testing Error Handling ===")
    
    request_id = "test_req_002"
    phone_number = "+1234567890"
    
    tracker = create_tracker(request_id, phone_number)
    
    # Test failed tool execution
    tool_exec = tracker.start_tool_execution("failing_tool", "clothing", {"test": "data"})
    await asyncio.sleep(0.05)
    tracker.complete_tool_execution(
        success=False,
        error="Tool execution failed: Connection timeout"
    )
    
    # Test LLM call with error
    llm_call = tracker.start_llm_call("o4-mini")
    await asyncio.sleep(0.1)
    tracker.complete_llm_call(
        prompt_tokens=500,
        completion_tokens=0,
        error="API rate limit exceeded"
    )
    
    summary = tracker.get_performance_summary()
    print("\nError handling test summary:")
    print(f"Total tool calls: {summary['performance_summary']['total_tool_calls']}")
    print(f"Failed tool: {summary['stage_timings']['tool_executions']['executions'][0]}")
    
    remove_tracker(request_id)
    print("\nError handling test completed!")


async def test_media_operations():
    """Test media operation tracking"""
    print("\n=== Testing Media Operations ===")
    
    request_id = "test_req_003"
    phone_number = "+1234567890"
    
    tracker = create_tracker(request_id, phone_number)
    
    # Track media download
    tracker.track_media_operation(
        url="https://api.twilio.com/media/123",
        operation_type="download",
        size_bytes=145678,
        success=True
    )
    
    # Track media upload
    tracker.track_media_operation(
        url="https://s3.amazonaws.com/bucket/image.jpg",
        operation_type="upload",
        size_bytes=145678,
        success=True
    )
    
    # Track failed media operation
    tracker.track_media_operation(
        url="https://api.twilio.com/media/456",
        operation_type="download",
        success=False,
        error="404 Not Found"
    )
    
    print("\nMedia operations tracked:")
    print(f"Total media operations: {len(tracker.media_operations)}")
    print(f"S3 operations: {tracker.resource_usage['s3_operations']}")
    
    remove_tracker(request_id)
    print("\nMedia operations test completed!")


async def test_cost_calculation():
    """Test cost calculation functionality"""
    print("\n=== Testing Cost Calculation ===")
    
    request_id = "test_req_004"
    phone_number = "+1234567890"
    
    tracker = create_tracker(request_id, phone_number)
    
    # Add multiple LLM calls with different token counts
    for i in range(3):
        llm_call = tracker.start_llm_call("o4-mini")
        await asyncio.sleep(0.01)
        tracker.complete_llm_call(
            prompt_tokens=1000 * (i + 1),
            completion_tokens=500 * (i + 1),
            tool_calls=[]
        )
    
    summary = tracker.get_performance_summary()
    
    print("\nCost calculation test:")
    print(f"Total LLM calls: {summary['performance_summary']['total_llm_calls']}")
    print(f"Total tokens used: {summary['performance_summary']['total_tokens_used']}")
    print(f"Estimated cost: ${summary['performance_summary']['total_cost_estimate_usd']:.4f}")
    
    remove_tracker(request_id)
    print("\nCost calculation test completed!")


async def test_concurrent_requests():
    """Test tracking multiple concurrent requests"""
    print("\n=== Testing Concurrent Request Tracking ===")
    
    async def process_request(request_id: str, phone: str, delay: float):
        tracker = create_tracker(request_id, phone)
        
        async with tracker.async_time_stage(StageType.LLM_PROCESSING):
            await asyncio.sleep(delay)
            tracker.start_llm_call("o4-mini")
            tracker.complete_llm_call(1000, 200, ["test_tool"])
        
        return tracker.get_performance_summary()
    
    # Process 3 concurrent requests
    tasks = [
        process_request("concurrent_001", "+1111111111", 0.1),
        process_request("concurrent_002", "+2222222222", 0.15),
        process_request("concurrent_003", "+3333333333", 0.2)
    ]
    
    results = await asyncio.gather(*tasks)
    
    print(f"\nProcessed {len(results)} concurrent requests")
    for i, result in enumerate(results):
        print(f"Request {i+1}: {result['performance_summary']['total_processing_time_ms']:.0f}ms")
    
    # Clean up
    for i in range(1, 4):
        remove_tracker(f"concurrent_00{i}")
    
    print("\nConcurrent request test completed!")


async def main():
    """Run all tests"""
    print("Starting Performance Logging Tests")
    print("=" * 50)
    
    try:
        await test_basic_tracking()
        await test_error_handling()
        await test_media_operations()
        await test_cost_calculation()
        await test_concurrent_requests()
        
        print("\n" + "=" * 50)
        print("All tests completed successfully!")
        
    except Exception as e:
        print(f"\nTest failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())