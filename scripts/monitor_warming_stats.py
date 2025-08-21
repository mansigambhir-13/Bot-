#!/usr/bin/env python3
"""
Production monitoring script for connection warming
Tracks performance metrics and identifies issues
"""
import asyncio
import httpx
import json
from datetime import datetime
import statistics
import argparse


class WarmingMonitor:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.response_times = []
        self.error_count = 0
        self.success_count = 0
        
    async def collect_metrics(self):
        """Collect performance metrics"""
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "health": None,
            "response_time": None,
            "errors": []
        }
        
        try:
            # Health check with timing
            start = asyncio.get_event_loop().time()
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/health")
                response_time = asyncio.get_event_loop().time() - start
                
                if response.status_code == 200:
                    metrics["health"] = response.json()
                    metrics["response_time"] = response_time
                    self.response_times.append(response_time)
                    self.success_count += 1
                else:
                    metrics["errors"].append(f"Health check failed: {response.status_code}")
                    self.error_count += 1
                    
        except Exception as e:
            metrics["errors"].append(f"Health check error: {str(e)}")
            self.error_count += 1
            
        return metrics
    
    def analyze_metrics(self, metrics):
        """Analyze collected metrics and generate insights"""
        insights = []
        
        if metrics["health"]:
            health = metrics["health"]
            
            # Check service status
            down_services = [s for s, status in health["services"].items() if not status]
            if down_services:
                insights.append(f"⚠️  Services down: {', '.join(down_services)}")
            
            # Check warming status
            if "warming_stats" in health:
                warming = health["warming_stats"]
                if warming["enabled"]:
                    stats = warming["stats"]
                    config = warming["config"]
                    
                    # Check MCP warming
                    if stats["mcp_connections_warmed"] < config["warm_count"]:
                        insights.append(
                            f"⚠️  MCP connections under-warmed: "
                            f"{stats['mcp_connections_warmed']}/{config['warm_count']}"
                        )
                    
                    # Check OpenAI warming
                    if not stats["openai_warmed"]:
                        insights.append("⚠️  OpenAI client not warmed")
                    
                    # Check recent errors
                    if stats["errors"]:
                        recent_errors = stats["errors"][-3:]
                        insights.append(f"⚠️  Recent warming errors: {len(stats['errors'])}")
                        for error in recent_errors:
                            insights.append(f"    - {error['service']}: {error['error'][:50]}...")
            
            # Check MCP pool
            if "mcp_pool_stats" in health:
                pool = health["mcp_pool_stats"]
                
                # Pool utilization
                if pool["total_connections"] > 0:
                    utilization = pool["in_use"] / pool["total_connections"] * 100
                    if utilization > 80:
                        insights.append(f"⚠️  High MCP pool utilization: {utilization:.0f}%")
                
                # Check for old connections
                if "connection_details" in pool:
                    for phone, details in pool["connection_details"].items():
                        if details["age_seconds"] > 3600:  # 1 hour
                            insights.append(
                                f"⚠️  Old connection: {phone} "
                                f"(age: {details['age_seconds']/3600:.1f}h)"
                            )
            
            # Check OpenAI manager
            if "openai_stats" in health:
                openai = health["openai_stats"]
                total_requests = openai["async_requests"] + openai["sync_requests"]
                
                if openai["shared_enabled"] and total_requests == 0:
                    insights.append("⚠️  OpenAI shared clients enabled but no requests processed")
        
        # Response time analysis
        if len(self.response_times) > 10:
            avg_response = statistics.mean(self.response_times[-10:])
            if avg_response > 1.0:
                insights.append(f"⚠️  High average response time: {avg_response:.2f}s")
        
        # Error rate
        total_checks = self.success_count + self.error_count
        if total_checks > 0:
            error_rate = self.error_count / total_checks * 100
            if error_rate > 5:
                insights.append(f"⚠️  High error rate: {error_rate:.1f}%")
        
        return insights
    
    async def run_continuous_monitoring(self, interval=10):
        """Run continuous monitoring"""
        print("Starting Connection Warming Monitor")
        print("=" * 60)
        print(f"Monitoring: {self.base_url}")
        print(f"Interval: {interval}s")
        print("Press Ctrl+C to stop")
        print("=" * 60)
        
        try:
            while True:
                metrics = await self.collect_metrics()
                insights = self.analyze_metrics(metrics)
                
                # Clear screen
                print("\033[2J\033[H")
                
                # Header
                print(f"Connection Warming Monitor - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print("=" * 60)
                
                # Basic stats
                print(f"\nHealth Check Stats:")
                print(f"  - Success: {self.success_count}")
                print(f"  - Errors: {self.error_count}")
                if self.response_times:
                    print(f"  - Avg Response Time: {statistics.mean(self.response_times[-10:]):.3f}s")
                
                # Service status
                if metrics["health"]:
                    health = metrics["health"]
                    print(f"\nService Status:")
                    for service, status in health["services"].items():
                        icon = "✓" if status else "✗"
                        print(f"  {icon} {service}")
                
                # Warming details
                if metrics["health"] and "warming_stats" in metrics["health"]:
                    warming = metrics["health"]["warming_stats"]
                    if warming["enabled"]:
                        stats = warming["stats"]
                        config = warming["config"]
                        
                        print(f"\nWarming Status:")
                        print(f"  - MCP Connections: {stats['mcp_connections_warmed']}/{config['warm_count']}")
                        print(f"  - OpenAI: {'✓' if stats['openai_warmed'] else '✗'}")
                        print(f"  - Keep-alive interval: {config['keep_alive_interval']}s")
                        
                        if stats['last_keep_alive']:
                            print(f"  - Last keep-alive: {stats['last_keep_alive']}")
                
                # Pool stats
                if metrics["health"] and "mcp_pool_stats" in metrics["health"]:
                    pool = metrics["health"]["mcp_pool_stats"]
                    print(f"\nConnection Pool:")
                    print(f"  - Total: {pool['total_connections']}")
                    print(f"  - In use: {pool['in_use']}")
                    print(f"  - Available: {pool['available']}")
                
                # Insights and warnings
                if insights:
                    print(f"\nInsights & Warnings:")
                    for insight in insights:
                        print(f"  {insight}")
                
                # Recent errors
                if metrics["errors"]:
                    print(f"\nRecent Errors:")
                    for error in metrics["errors"]:
                        print(f"  - {error}")
                
                await asyncio.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\nMonitoring stopped.")
            print(f"Total checks: {self.success_count + self.error_count}")
            print(f"Success rate: {self.success_count / (self.success_count + self.error_count) * 100:.1f}%")
    
    async def run_single_check(self):
        """Run a single check and print results"""
        metrics = await self.collect_metrics()
        insights = self.analyze_metrics(metrics)
        
        print("Connection Warming Status Check")
        print("=" * 60)
        print(f"Timestamp: {metrics['timestamp']}")
        print(f"Endpoint: {self.base_url}")
        
        if metrics["health"]:
            print(f"\n✓ Health check successful (response time: {metrics['response_time']:.3f}s)")
            
            # Print detailed status
            health = metrics["health"]
            print(f"\nServices:")
            for service, status in health["services"].items():
                print(f"  {'✓' if status else '✗'} {service}")
            
            # Warming status
            if "warming_stats" in health and health["warming_stats"]["enabled"]:
                stats = health["warming_stats"]["stats"]
                print(f"\nWarming Status:")
                print(f"  - MCP connections warmed: {stats['mcp_connections_warmed']}")
                print(f"  - OpenAI warmed: {stats['openai_warmed']}")
                print(f"  - Errors: {len(stats['errors'])}")
            
            # Pool status
            if "mcp_pool_stats" in health:
                pool = health["mcp_pool_stats"]
                print(f"\nMCP Pool:")
                print(f"  - Connections: {pool['total_connections']}/{pool['max_connections']}")
                print(f"  - Utilization: {pool['in_use']}/{pool['total_connections']}")
            
            # OpenAI status
            if "openai_stats" in health:
                openai = health["openai_stats"]
                print(f"\nOpenAI Manager:")
                print(f"  - Shared clients: {'Enabled' if openai['shared_enabled'] else 'Disabled'}")
                print(f"  - Total requests: {openai['async_requests'] + openai['sync_requests']}")
        else:
            print(f"\n✗ Health check failed")
            if metrics["errors"]:
                for error in metrics["errors"]:
                    print(f"  - {error}")
        
        if insights:
            print(f"\nInsights:")
            for insight in insights:
                print(f"  {insight}")
        
        print("\n" + "=" * 60)


async def main():
    parser = argparse.ArgumentParser(description="Monitor connection warming statistics")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL of the service")
    parser.add_argument("--interval", type=int, default=10, help="Monitoring interval in seconds")
    parser.add_argument("--once", action="store_true", help="Run single check and exit")
    
    args = parser.parse_args()
    
    monitor = WarmingMonitor(args.url)
    
    if args.once:
        await monitor.run_single_check()
    else:
        await monitor.run_continuous_monitoring(args.interval)


if __name__ == "__main__":
    asyncio.run(main())