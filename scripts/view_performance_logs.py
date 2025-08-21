#!/usr/bin/env python3
"""
View Performance Logs
Simple script to view and filter performance logs
"""

import json
import sys
import os
from datetime import datetime
import argparse

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def view_logs(log_file: str, last_n: int = None, request_id: str = None, 
              min_time_ms: float = None, format_output: str = "summary"):
    """View performance logs with various filters"""
    
    if not os.path.exists(log_file):
        print(f"Log file not found: {log_file}")
        print(f"No performance logs have been recorded yet.")
        print(f"Logs will be saved to: {log_file}")
        return
    
    logs = []
    
    # Read all logs
    with open(log_file, 'r') as f:
        for line in f:
            try:
                line = line.strip()
                if line:
                    entry = json.loads(line)
                    logs.append(entry)
            except json.JSONDecodeError:
                continue
    
    if not logs:
        print("No performance logs found in file.")
        return
    
    # Apply filters
    filtered_logs = logs
    
    if request_id:
        filtered_logs = [
            log for log in filtered_logs 
            if log.get('performance_data', {}).get('request_id') == request_id
        ]
    
    if min_time_ms:
        # Convert ms to seconds for comparison
        min_time_seconds = min_time_ms / 1000
        filtered_logs = [
            log for log in filtered_logs 
            if log.get('performance_data', {}).get('performance_summary', {}).get('total_processing_time_seconds', 0) >= min_time_seconds
        ]
    
    # Get last N logs
    if last_n:
        filtered_logs = filtered_logs[-last_n:]
    
    # Display logs
    print(f"\nFound {len(filtered_logs)} matching log entries\n")
    print("=" * 80)
    
    for i, log_entry in enumerate(filtered_logs, 1):
        logged_at = log_entry.get('logged_at', 'Unknown')
        perf_data = log_entry.get('performance_data', {})
        
        if format_output == "summary":
            display_summary(i, logged_at, perf_data)
        elif format_output == "detailed":
            display_detailed(i, logged_at, perf_data)
        elif format_output == "json":
            print(json.dumps(log_entry, indent=2))
            print("-" * 80)


def display_summary(index: int, logged_at: str, perf_data: dict):
    """Display summary view of performance log"""
    request_id = perf_data.get('request_id', 'Unknown')
    summary = perf_data.get('performance_summary', {})
    
    total_time_seconds = summary.get('total_processing_time_seconds', 0)
    llm_calls = summary.get('total_llm_calls', 0)
    tool_calls = summary.get('total_tool_calls', 0)
    tokens = summary.get('total_tokens_used', 0)
    cost = summary.get('total_cost_estimate_usd', 0)
    
    message_preview = perf_data.get('message_content_preview', 'N/A')
    has_media = perf_data.get('has_media', False)
    
    print(f"{index}. Request ID: {request_id}")
    print(f"   Time: {logged_at}")
    print(f"   Message: {message_preview}")
    print(f"   Media: {'Yes' if has_media else 'No'}")
    print(f"   Total Time: {total_time_seconds:.3f}s")
    print(f"   LLM Calls: {llm_calls} | Tool Calls: {tool_calls}")
    print(f"   Tokens: {tokens} | Cost: ${cost:.4f}")
    print("-" * 80)


def display_detailed(index: int, logged_at: str, perf_data: dict):
    """Display detailed view of performance log"""
    request_id = perf_data.get('request_id', 'Unknown')
    summary = perf_data.get('performance_summary', {})
    stages = perf_data.get('stage_timings', {})
    
    print(f"{index}. Request ID: {request_id}")
    print(f"   Logged at: {logged_at}")
    print(f"   Message: {perf_data.get('message_content_preview', 'N/A')}")
    print()
    
    # Overall summary
    print("   Overall Performance:")
    total_time_seconds = summary.get('total_processing_time_seconds', 0)
    print(f"     Total Time: {total_time_seconds:.3f}s")
    print(f"     LLM Calls: {summary.get('total_llm_calls', 0)}")
    print(f"     Tool Calls: {summary.get('total_tool_calls', 0)}")
    print(f"     Tokens Used: {summary.get('total_tokens_used', 0)}")
    print(f"     Est. Cost: ${summary.get('total_cost_estimate_usd', 0):.4f}")
    print()
    
    # Stage breakdown
    print("   Stage Breakdown:")
    for stage_name, stage_data in stages.items():
        if isinstance(stage_data, dict) and 'total_time_seconds' in stage_data:
            print(f"     {stage_name}: {stage_data['total_time_seconds']:.3f}s")
    print()
    
    # Tool executions
    tool_execs = stages.get('tool_executions', {}).get('executions', [])
    if tool_execs:
        print("   Tools Executed:")
        for tool in tool_execs:
            tool_name = tool.get('tool_name', 'Unknown')
            time_seconds = tool.get('execution_time_seconds', 0)
            print(f"     - {tool_name}: {time_seconds:.3f}s")
    
    print("-" * 80)


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="View performance logs")
    parser.add_argument("--log-file", 
                       default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
                                          "logs", "performance.log"),
                       help="Path to performance log file")
    parser.add_argument("--last", "-n", type=int, 
                       help="Show last N log entries")
    parser.add_argument("--request-id", "-r",
                       help="Filter by specific request ID")
    parser.add_argument("--min-time", type=float,
                       help="Show only requests taking more than X milliseconds")
    parser.add_argument("--format", choices=["summary", "detailed", "json"], 
                       default="summary",
                       help="Output format")
    
    args = parser.parse_args()
    
    view_logs(
        log_file=args.log_file,
        last_n=args.last,
        request_id=args.request_id,
        min_time_ms=args.min_time,
        format_output=args.format
    )


if __name__ == "__main__":
    main()