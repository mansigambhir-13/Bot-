#!/usr/bin/env python3
"""
Health check script for Docker containers
"""
import sys
import os
import redis
from pymongo import MongoClient
import httpx
import asyncio


def check_mongodb():
    """Check MongoDB connection"""
    try:
        uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        return True, "MongoDB is healthy"
    except Exception as e:
        return False, f"MongoDB error: {str(e)}"


def check_redis():
    """Check Redis connection"""
    try:
        host = os.getenv("REDIS_HOST", "localhost")
        port = int(os.getenv("REDIS_PORT", 6379))
        password = os.getenv("REDIS_PASSWORD")
        
        r = redis.Redis(
            host=host, 
            port=port, 
            password=password,
            socket_connect_timeout=5
        )
        r.ping()
        return True, "Redis is healthy"
    except Exception as e:
        return False, f"Redis error: {str(e)}"


async def check_webhook_server():
    """Check if webhook server is responding"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://localhost:8000/health",
                timeout=5.0
            )
            if response.status_code == 200:
                return True, "Webhook server is healthy"
            else:
                return False, f"Webhook server returned {response.status_code}"
    except Exception as e:
        return False, f"Webhook server error: {str(e)}"


async def main():
    """Run all health checks"""
    print("Running health checks...")
    
    # Check MongoDB
    mongo_ok, mongo_msg = check_mongodb()
    print(f"MongoDB: {'✓' if mongo_ok else '✗'} {mongo_msg}")
    
    # Check Redis
    redis_ok, redis_msg = check_redis()
    print(f"Redis: {'✓' if redis_ok else '✗'} {redis_msg}")
    
    # Check webhook server (if applicable)
    if os.getenv("CHECK_WEBHOOK", "false").lower() == "true":
        webhook_ok, webhook_msg = await check_webhook_server()
        print(f"Webhook: {'✓' if webhook_ok else '✗'} {webhook_msg}")
    
    # Exit with appropriate code
    if not (mongo_ok and redis_ok):
        sys.exit(1)
    
    print("\nAll checks passed! ✓")
    sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())