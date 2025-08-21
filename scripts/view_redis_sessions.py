#!/usr/bin/env python3
"""
View current Redis sessions for the clothing try-on bot
"""

import os
import sys
import asyncio
import redis.asyncio as redis
import json
from typing import List, Dict, Any

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def list_active_sessions():
    """List all active user sessions in Redis"""
    
    print("📊 Active User Sessions in Redis")
    print("="*60)
    
    # Connect to Redis
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    try:
        redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
        
        # Get all session keys
        session_keys = await redis_client.keys("session:*")
        
        if not session_keys:
            print("📭 No active sessions found")
            return
        
        print(f"Found {len(session_keys)} active sessions:")
        print("-" * 60)
        
        for key in session_keys:
            phone = key.decode('utf-8').replace("session:", "")
            
            # Get session data
            session_data = await redis_client.get(key)
            if session_data:
                try:
                    session = json.loads(session_data)
                    
                    print(f"\n📱 {phone}")
                    print(f"   Created: {session.get('created_at', 'Unknown')}")
                    print(f"   Last Updated: {session.get('last_updated', 'Unknown')}")
                    
                    # User details
                    user_details = session.get('user_details', {})
                    if user_details.get('name'):
                        print(f"   Name: {user_details['name']}")
                    
                    # Browsing state
                    browsing = session.get('browsing_state', {})
                    if browsing.get('current_category'):
                        print(f"   Current Category: {browsing['current_category']}")
                    if browsing.get('viewed_items'):
                        print(f"   Viewed Items: {len(browsing['viewed_items'])} items")
                    
                    # Try-on state
                    tryon = session.get('tryon_state', {})
                    if tryon.get('user_image_uploaded'):
                        print("   ✅ Has uploaded photo for try-on")
                        if tryon.get('user_image_url'):
                            print(f"      Image URL: {tryon['user_image_url']}")
                    if tryon.get('last_tryon_result'):
                        print(f"   🎨 Last try-on result: {tryon['last_tryon_result']}")
                    
                    # Order state
                    order = session.get('order_state', {})
                    if order.get('selected_items'):
                        print(f"   🛒 Selected items: {len(order['selected_items'])}")
                        for item in order['selected_items']:
                            if isinstance(item, dict):
                                print(f"      - {item.get('sku', 'Unknown')} ({item.get('size', 'N/A')})")
                    
                    # Conversation history
                    history = session.get('conversation_history', [])
                    print(f"   💬 Messages: {len(history)}")
                    if history:
                        last_message = history[-1]
                        print(f"   Last message: {last_message.get('role', 'unknown')} - {last_message.get('content', '')[:50]}...")
                
                except json.JSONDecodeError:
                    print(f"\n❌ {phone} - Invalid session data")
            
            # Get TTL
            ttl = await redis_client.ttl(key)
            if ttl > 0:
                hours = ttl // 3600
                minutes = (ttl % 3600) // 60
                print(f"   ⏰ Expires in: {hours}h {minutes}m")
            else:
                print(f"   ⏰ TTL: {ttl}")
        
        await redis_client.close()
        
    except Exception as e:
        print(f"❌ Error connecting to Redis: {e}")


async def view_session_details(phone_number: str):
    """View detailed session data for a specific user"""
    
    print(f"🔍 Session Details for {phone_number}")
    print("="*60)
    
    # Connect to Redis
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    try:
        redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
        
        # Get session data
        key = f"session:{phone_number}"
        session_data = await redis_client.get(key)
        
        if not session_data:
            print(f"❌ No session found for {phone_number}")
            return
        
        try:
            session = json.loads(session_data)
            print(json.dumps(session, indent=2, default=str))
        except json.JSONDecodeError:
            print(f"❌ Invalid session data: {session_data}")
        
        await redis_client.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")


async def clear_session(phone_number: str):
    """Clear session for a specific user"""
    
    print(f"🗑️ Clearing Session for {phone_number}")
    print("="*60)
    
    # Connect to Redis
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    try:
        redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
        
        key = f"session:{phone_number}"
        result = await redis_client.delete(key)
        
        if result:
            print(f"✅ Session cleared for {phone_number}")
        else:
            print(f"❌ No session found for {phone_number}")
        
        await redis_client.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")


async def clear_all_sessions():
    """Clear all user sessions"""
    
    print("🗑️ Clearing All Sessions")
    print("="*60)
    
    # Connect to Redis
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    redis_db = int(os.getenv("REDIS_DB", 0))
    
    try:
        redis_client = await redis.from_url(f"redis://{redis_host}:{redis_port}/{redis_db}")
        
        # Get all session keys
        session_keys = await redis_client.keys("session:*")
        
        if not session_keys:
            print("📭 No sessions to clear")
            return
        
        # Delete all session keys
        result = await redis_client.delete(*session_keys)
        print(f"✅ Cleared {result} sessions")
        
        await redis_client.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Manage Redis sessions")
    parser.add_argument(
        "action",
        choices=["list", "view", "clear", "clear-all"],
        help="Action to perform"
    )
    parser.add_argument(
        "--phone",
        help="Phone number for view/clear actions"
    )
    
    args = parser.parse_args()
    
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    if args.action == "list":
        asyncio.run(list_active_sessions())
    
    elif args.action == "view":
        if not args.phone:
            print("❌ Phone number required for view action")
        else:
            asyncio.run(view_session_details(args.phone))
    
    elif args.action == "clear":
        if not args.phone:
            print("❌ Phone number required for clear action")
        else:
            asyncio.run(clear_session(args.phone))
    
    elif args.action == "clear-all":
        response = input("⚠️  This will clear all user sessions. Continue? (yes/no): ")
        if response.lower() == "yes":
            asyncio.run(clear_all_sessions())
        else:
            print("❌ Cancelled")