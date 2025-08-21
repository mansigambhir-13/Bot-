#!/usr/bin/env python3
"""
Start the optimized clothing try-on bot with parallel message sending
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

def check_cerebras_config():
    """Check if Cerebras configuration is present"""
    required_vars = ["CEREBRAS_API_KEY"]
    missing = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)
    
    return missing

def main():
    print("🚀 Starting Optimized Clothing Try-On Bot...")
    print("✨ Features: Cerebras LLM + Parallel Message Sending")
    
    # Load environment
    from dotenv import load_dotenv
    load_dotenv()
    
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
    
    # Check Cerebras configuration
    missing_vars = check_cerebras_config()
    if missing_vars:
        print(f"\n❌ Missing Cerebras configuration: {', '.join(missing_vars)}")
        print("📝 Please add CEREBRAS_API_KEY to your .env file")
        print("   Get your API key from: https://cloud.cerebras.ai/")
        return
    print("✅ Cerebras configuration found")
    
    # Check Twilio configuration
    twilio_vars = ["TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_NUMBER"]
    missing_twilio = [var for var in twilio_vars if not os.getenv(var)]
    if missing_twilio:
        print(f"\n❌ Missing Twilio configuration: {', '.join(missing_twilio)}")
        print("📝 Please add these to your .env file")
        return
    print("✅ Twilio configuration found")
    
    # Start webhook server
    print("\n🌐 Starting Optimized WhatsApp webhook server...")
    print("📱 Make sure to configure your Twilio webhook URL")
    print("🔗 Use ngrok or similar to expose port 8000")
    print("\n⚡ Optimizations enabled:")
    print("  - Cerebras LLM for fast inference")
    print("  - Parallel message sending (78% faster)")
    print("  - Connection warming and pooling")
    print("  - Performance tracking\n")
    
    os.chdir(project_root)
    subprocess.run([
        sys.executable,
        "-m",
        "uvicorn",
        "src.webhook.twilio_webhook_optimized:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ])

if __name__ == "__main__":
    main()