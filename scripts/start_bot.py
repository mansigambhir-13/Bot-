#!/usr/bin/env python3
"""
Start the clothing try-on bot services
"""
import os
import sys
import subprocess
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def check_redis():
    """Check if Redis is running"""
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, decode_responses=True)
        r.ping()
        return True
    except:
        return False

def check_mongodb():
    """Check if MongoDB is running"""
    try:
        from pymongo import MongoClient
        client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017"), 
                           serverSelectionTimeoutMS=2000)
        client.server_info()
        return True
    except:
        return False

def main():
    print("🚀 Starting Clothing Try-On Bot...")
    
    # Check prerequisites
    print("\n📋 Checking prerequisites...")
    
    if not check_redis():
        print("❌ Redis is not running. Please start Redis first:")
        print("   redis-server")
        return
    print("✅ Redis is running")
    
    if not check_mongodb():
        print("❌ MongoDB is not running. Please start MongoDB first")
        return
    print("✅ MongoDB is running")
    
    # Check environment
    if not os.path.exists(".env"):
        print("\n❌ .env file not found. Creating from template...")
        subprocess.run(["cp", ".env.example", ".env"])
        print("📝 Please edit .env with your credentials")
        return
    
    # Start webhook server
    print("\n🌐 Starting WhatsApp webhook server...")
    print("📱 Make sure to configure your Twilio webhook URL")
    print("🔗 Use ngrok or similar to expose port 8000\n")
    
    os.chdir(project_root)
    subprocess.run([
        sys.executable,
        "-m",
        "uvicorn",
        "src.webhook.twilio_webhook:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ])

if __name__ == "__main__":
    main()