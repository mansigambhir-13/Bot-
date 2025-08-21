#!/usr/bin/env python3
"""
Start the clothing try-on bot services with EnableX webhook
"""
import os
import sys
import subprocess
import time
from pathlib import Path
from dotenv import load_dotenv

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

def check_enablex_config():
    """Check if EnableX configuration is present"""
    required_vars = ["ENABLEX_APP_ID", "ENABLEX_APP_KEY", "ENABLEX_WHATSAPP_NUMBER"]
    missing = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)
    
    return missing

def main():
    print("🚀 Starting Clothing Try-On Bot with EnableX...")
    
    # Load environment variables from .env file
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
    
    # Check EnableX configuration
    missing_vars = check_enablex_config()
    if missing_vars:
        print(f"\n❌ Missing EnableX configuration: {', '.join(missing_vars)}")
        print("📝 Please add these to your .env file:")
        print("   ENABLEX_APP_ID=your_app_id")
        print("   ENABLEX_APP_KEY=your_app_key")
        print("   ENABLEX_WHATSAPP_NUMBER=your_whatsapp_number")
        return
    print("✅ EnableX configuration found")
    
    # Start webhook server
    print("\n🌐 Starting EnableX WhatsApp webhook server...")
    print("📱 Make sure to configure your EnableX webhook URL")
    print("🔗 Use ngrok or similar to expose port 8000")
    print("📖 See docs/ENABLEX_INTEGRATION_GUIDE.md for setup instructions\n")
    
    os.chdir(project_root)
    subprocess.run([
        sys.executable,
        "-m",
        "uvicorn",
        "src.webhook.enablex_webhook:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ])

if __name__ == "__main__":
    main()