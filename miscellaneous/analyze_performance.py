#!/usr/bin/env python3
"""
Performance Analysis Script
Analyzes performance logs to generate statistics and insights
"""

import json
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any
import statistics
from collections import defaultdict

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def parse_performance_logs(log_file: str) -> List[Dict[str, Any]]:
    """Parse performance logs from file"""
    logs = []
    
    if not os.path.exists(log_file):
        print(f"Log file not found: {log_file}")
        return logs
    
    with open(log_file, 'r') as f:
        for line_num, line in enumerate(f, 1):
            try:
                line = line.strip()
                if not line:
                    continue
                
                # Parse JSON line
                entry = json.loads(line)
                
                # Extract performance data
                if 'performance_data' in entry:
                    logs.append(entry['performance_data'])
                elif 'performance_summary' in entry:
                    # Handle old format if exists
                    logs.append(entry)
                    
            except json.JSONDecodeError as e:
                print(f"Warning: Failed to parse line {line_num}: {e}")
                continue
            except Exception as e:
                print(f"Warning: Error processing line {line_num}: {e}")
                continue
    
    return logs


def analyze_performance_metrics(logs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze performance metrics from logs"""
    
    if not logs:
        return {"error": "No performance logs found"}
    
    # Extract key metrics
    total_times = []
    llm_calls = []
    tool_calls = []
    token_counts = []
    costs = []
    
    # Stage timings (in seconds)
    webhook_times = []
    session_times = []
    llm_times = []
    tool_times = []
    response_times = []
    
    # Tool-specific metrics
    tool_metrics = defaultdict(list)
    
    # Message type breakdown
    message_types = {"text": 0, "media": 0, "mixed": 0}
    
    for log in logs:
        summary = log.get("performance_summary", {})
        
        # Overall metrics
        total_times.append(summary.get("total_processing_time_seconds", 0))
        llm_calls.append(summary.get("total_llm_calls", 0))
        tool_calls.append(summary.get("total_tool_calls", 0))
        token_counts.append(summary.get("total_tokens_used", 0))
        costs.append(summary.get("total_cost_estimate_usd", 0))
        
        # Stage timings (all in seconds now)
        stages = log.get("stage_timings", {})
        webhook_times.append(stages.get("webhook_processing", {}).get("total_time_seconds", 0))
        session_times.append(stages.get("session_operations", {}).get("total_time_seconds", 0))
        llm_times.append(stages.get("llm_processing", {}).get("total_time_seconds", 0))
        tool_times.append(stages.get("tool_executions", {}).get("total_time_seconds", 0))
        response_times.append(stages.get("response_delivery", {}).get("total_time_seconds", 0))
        
        # Tool execution details
        for tool_exec in stages.get("tool_executions", {}).get("executions", []):
            tool_name = tool_exec.get("tool_name")
            if tool_name:
                tool_metrics[tool_name].append({
                    "time_seconds": tool_exec.get("execution_time_seconds", 0),
                    "success": tool_exec.get("success", False),
                    "size_bytes": tool_exec.get("result_size_bytes", 0)
                })
        
        # Message type
        if log.get("has_media") and log.get("message_content_preview"):
            message_types["mixed"] += 1
        elif log.get("has_media"):
            message_types["media"] += 1
        else:
            message_types["text"] += 1
    
    # Calculate statistics
    def calculate_stats(values):
        if not values:
            return {"count": 0}
        
        sorted_values = sorted(values)
        return {
            "count": len(values),
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "p50": sorted_values[int(len(sorted_values) * 0.5)],
            "p90": sorted_values[int(len(sorted_values) * 0.9)] if len(sorted_values) > 1 else sorted_values[0],
            "p99": sorted_values[int(len(sorted_values) * 0.99)] if len(sorted_values) > 10 else sorted_values[-1],
            "min": min(values),
            "max": max(values),
            "std_dev": statistics.stdev(values) if len(values) > 1 else 0
        }
    
    # Analyze tool performance
    tool_analysis = {}
    for tool_name, metrics in tool_metrics.items():
        exec_times = [m["time_seconds"] for m in metrics]
        success_count = sum(1 for m in metrics if m["success"])
        
        tool_analysis[tool_name] = {
            "execution_stats": calculate_stats(exec_times),
            "success_rate": (success_count / len(metrics) * 100) if metrics else 0,
            "total_calls": len(metrics),
            "avg_result_size": statistics.mean([m["size_bytes"] for m in metrics]) if metrics else 0
        }
    
    return {
        "summary": {
            "total_requests": len(logs),
            "date_range": {
                "start": min(log["timestamp"] for log in logs) if logs else None,
                "end": max(log["timestamp"] for log in logs) if logs else None
            },
            "message_types": message_types
        },
        "overall_performance": {
            "total_processing_time": calculate_stats(total_times),
            "llm_calls_per_request": calculate_stats(llm_calls),
            "tool_calls_per_request": calculate_stats(tool_calls),
            "tokens_per_request": calculate_stats(token_counts),
            "cost_per_request_usd": calculate_stats(costs),
            "total_cost_usd": sum(costs)
        },
        "stage_performance": {
            "webhook_processing": calculate_stats(webhook_times),
            "session_operations": calculate_stats(session_times),
            "llm_processing": calculate_stats(llm_times),
            "tool_execution": calculate_stats(tool_times),
            "response_delivery": calculate_stats(response_times)
        },
        "tool_performance": tool_analysis,
        "bottlenecks": identify_bottlenecks(
            webhook_times, session_times, llm_times, tool_times, response_times
        )
    }


def identify_bottlenecks(webhook_times, session_times, llm_times, tool_times, response_times):
    """Identify performance bottlenecks"""
    bottlenecks = []
    
    # Check for slow stages (all times are now in seconds)
    stage_avgs = {
        "webhook_processing": statistics.mean(webhook_times) if webhook_times else 0,
        "session_operations": statistics.mean(session_times) if session_times else 0,
        "llm_processing": statistics.mean(llm_times) if llm_times else 0,
        "tool_execution": statistics.mean(tool_times) if tool_times else 0,
        "response_delivery": statistics.mean(response_times) if response_times else 0
    }
    
    # Find stages that take more than 30% of total time
    total_avg = sum(stage_avgs.values())
    for stage, avg_time in stage_avgs.items():
        if total_avg > 0 and (avg_time / total_avg) > 0.3:
            bottlenecks.append({
                "stage": stage,
                "avg_time_seconds": avg_time,
                "percentage_of_total": (avg_time / total_avg) * 100
            })
    
    return sorted(bottlenecks, key=lambda x: x["avg_time_seconds"], reverse=True)


def print_analysis_report(analysis: Dict[str, Any]):
    """Print formatted analysis report"""
    print("\n" + "="*80)
    print("PERFORMANCE ANALYSIS REPORT")
    print("="*80)
    
    # Summary
    summary = analysis["summary"]
    print(f"\nTotal Requests Analyzed: {summary['total_requests']}")
    if summary["date_range"]["start"]:
        print(f"Date Range: {summary['date_range']['start']} to {summary['date_range']['end']}")
    print(f"Message Types: Text={summary['message_types']['text']}, "
          f"Media={summary['message_types']['media']}, "
          f"Mixed={summary['message_types']['mixed']}")
    
    # Overall Performance
    print("\n" + "-"*40)
    print("OVERALL PERFORMANCE METRICS")
    print("-"*40)
    
    perf = analysis["overall_performance"]
    print(f"\nTotal Processing Time (seconds):")
    print_stats(perf["total_processing_time"], is_time_ms=False)
    
    print(f"\nLLM Calls per Request:")
    print_stats(perf["llm_calls_per_request"], is_time_ms=False)
    
    print(f"\nTool Calls per Request:")
    print_stats(perf["tool_calls_per_request"], is_time_ms=False)
    
    print(f"\nTokens per Request:")
    print_stats(perf["tokens_per_request"], is_time_ms=False)
    
    print(f"\nCost per Request (USD):")
    print_stats(perf["cost_per_request_usd"], is_time_ms=False)
    print(f"Total Cost: ${perf['total_cost_usd']:.4f}")
    
    # Stage Performance
    print("\n" + "-"*40)
    print("STAGE PERFORMANCE BREAKDOWN")
    print("-"*40)
    
    stages = analysis["stage_performance"]
    for stage_name, stats in stages.items():
        print(f"\n{stage_name.replace('_', ' ').title()}:")
        print_stats(stats)
    
    # Tool Performance
    print("\n" + "-"*40)
    print("TOOL PERFORMANCE ANALYSIS")
    print("-"*40)
    
    tools = analysis["tool_performance"]
    for tool_name, tool_data in sorted(tools.items(), 
                                     key=lambda x: x[1]["total_calls"], 
                                     reverse=True):
        print(f"\n{tool_name}:")
        print(f"  Total Calls: {tool_data['total_calls']}")
        print(f"  Success Rate: {tool_data['success_rate']:.1f}%")
        print(f"  Avg Result Size: {tool_data['avg_result_size']:.0f} bytes")
        print(f"  Execution Time (ms):")
        print_stats(tool_data["execution_stats"], indent=4)
    
    # Bottlenecks
    print("\n" + "-"*40)
    print("PERFORMANCE BOTTLENECKS")
    print("-"*40)
    
    bottlenecks = analysis["bottlenecks"]
    if bottlenecks:
        for bottleneck in bottlenecks:
            print(f"\n{bottleneck['stage'].replace('_', ' ').title()}:")
            avg_time_seconds = bottleneck['avg_time_seconds']
            print(f"  Average Time: {avg_time_seconds:.3f}s")
            print(f"  Percentage of Total: {bottleneck['percentage_of_total']:.1f}%")
    else:
        print("\nNo significant bottlenecks identified.")
    
    print("\n" + "="*80)


def print_stats(stats: Dict[str, float], indent: int = 2, is_time_ms: bool = False):
    """Print statistics in a formatted way"""
    indent_str = " " * indent
    if stats.get("count", 0) == 0:
        print(f"{indent_str}No data available")
        return
    
    print(f"{indent_str}Mean: {stats.get('mean', 0):.3f}")
    print(f"{indent_str}Median: {stats.get('median', 0):.3f}")
    print(f"{indent_str}P90: {stats.get('p90', 0):.3f}")
    print(f"{indent_str}P99: {stats.get('p99', 0):.3f}")
    print(f"{indent_str}Min: {stats.get('min', 0):.3f}")
    print(f"{indent_str}Max: {stats.get('max', 0):.3f}")
    if stats.get('std_dev', 0) > 0:
        print(f"{indent_str}Std Dev: {stats.get('std_dev', 0):.3f}")


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Analyze performance logs")
    parser.add_argument("--log-file", default="logs/performance.log",
                       help="Path to log file containing performance data")
    parser.add_argument("--output", choices=["console", "json"], default="console",
                       help="Output format")
    
    args = parser.parse_args()
    
    # Parse logs
    print(f"Parsing logs from: {args.log_file}")
    logs = parse_performance_logs(args.log_file)
    
    if not logs:
        print("No performance logs found in the file.")
        print("\nMake sure the log file contains performance data in the expected format.")
        print("Performance logs should include 'performance_data' or 'performance_summary' JSON objects.")
        return
    
    print(f"Found {len(logs)} performance log entries")
    
    # Analyze
    analysis = analyze_performance_metrics(logs)
    
    # Output results
    if args.output == "json":
        print(json.dumps(analysis, indent=2))
    else:
        print_analysis_report(analysis)


if __name__ == "__main__":
    main()