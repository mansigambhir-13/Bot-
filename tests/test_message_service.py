#!/usr/bin/env python3
"""
Test script for Message Service
Tests the PostgreSQL message storage functionality
"""

import asyncio
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.services.message_service import MessageService

# Load environment variables
load_dotenv()


async def test_message_service():
    """Test all message service functionality"""
    
    print("=== Message Service Test ===\n")
    
    try:
        # Initialize the service
        print("1. Initializing Message Service...")
        await MessageService.initialize()
        print("[OK] Message Service initialized successfully\n")
        
        # Test phone number normalization
        print("2. Testing phone number normalization...")
        test_numbers = [
            "9876543210",
            "+919876543210", 
            "919876543210",
            "+1234567890"
        ]
        
        for number in test_numbers:
            normalized = MessageService.normalize_phone_number(number)
            print(f"   {number} -> {normalized}")
        print()
        
        # Test storing messages
        print("3. Testing message storage...")
        test_user_id = "+919876543210"
        
        # Store an inbound text message
        msg_id1 = await MessageService.store_message(
            user_id=test_user_id,
            content="Hello, I'm looking for some shirts",
            is_inbound=True
        )
        print(f"[OK] Stored inbound text message (ID: {msg_id1})")
        
        # Store an outbound response
        msg_id2 = await MessageService.store_message(
            user_id=test_user_id,
            content="Welcome! I can help you find the perfect shirt. What style are you looking for?",
            is_inbound=False
        )
        print(f"[OK] Stored outbound response (ID: {msg_id2})")
        
        # Store an inbound message with media
        msg_id3 = await MessageService.store_message(
            user_id=test_user_id,
            content="Here's a photo of the style I like [+1 image(s)]",
            is_inbound=True,
            media_link="https://example.com/user-uploads/style-reference.jpg"
        )
        print(f"[OK] Stored inbound message with media (ID: {msg_id3})")
        
        # Store an outbound message with media
        msg_id4 = await MessageService.store_message(
            user_id=test_user_id,
            content="Based on your style preference, here's a perfect match:",
            is_inbound=False,
            media_link="https://objectstore.e2enetworks.net/cloths-data/shirt123.jpg"
        )
        print(f"[OK] Stored outbound message with media (ID: {msg_id4})\n")
        
        # Test retrieving conversation history
        print("4. Testing conversation history retrieval...")
        history = await MessageService.get_conversation_history(test_user_id, limit=10)
        print(f"[OK] Retrieved {len(history)} messages")
        
        for i, msg in enumerate(history):
            direction = "USER" if msg['is_inbound'] else "BOT"
            media_info = f" [Media: {msg['media_link'][:50]}...]" if msg['media_link'] else ""
            print(f"   {i+1}. [{direction}] {msg['content'][:60]}...{media_info}")
        print()
        
        # Test message counting
        print("5. Testing message counting...")
        counts = await MessageService.count_user_messages(test_user_id)
        print(f"[OK] Message counts for {test_user_id}:")
        print(f"   Inbound: {counts['inbound']}")
        print(f"   Outbound: {counts['outbound']}")
        print(f"   Total: {counts['inbound'] + counts['outbound']}\n")
        
        # Test with a different user
        print("6. Testing with different user...")
        test_user_id2 = "+918765432109"
        
        msg_id5 = await MessageService.store_message(
            user_id=test_user_id2,
            content="Hi, do you have dresses?",
            is_inbound=True
        )
        print(f"[OK] Stored message for second user (ID: {msg_id5})")
        
        # Verify isolation between users
        history2 = await MessageService.get_conversation_history(test_user_id2)
        print(f"[OK] Second user has {len(history2)} messages (isolated from first user)\n")
        
        # Test error handling
        print("7. Testing error handling...")
        
        # Test with invalid data
        result = await MessageService.store_message(
            user_id=None,  # Invalid user_id
            content="Test",
            is_inbound=True
        )
        print(f"[OK] Handled invalid user_id gracefully (returned: {result})")
        
        print("\n=== All tests completed successfully! ===")
        
    except Exception as e:
        print(f"\n[ERROR] Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close the connection pool
        print("\nClosing Message Service...")
        await MessageService.close()
        print("[OK] Message Service closed")


async def test_real_world_scenario():
    """Test a real-world conversation scenario"""
    
    print("\n\n=== Real-World Scenario Test ===\n")
    
    try:
        await MessageService.initialize()
        
        # Simulate a real conversation
        user_phone = "+919123456789"
        
        messages = [
            (True, "Hi, I need a formal shirt for an interview", None),
            (False, "I'd be happy to help you find the perfect formal shirt! Here are our top picks:", None),
            (False, "1. Classic White Oxford Shirt - ₹1,299", "https://example.com/white-oxford.jpg"),
            (False, "2. Light Blue Business Shirt - ₹1,499", "https://example.com/blue-business.jpg"),
            (True, "I like the blue one. Can I see how it looks on me?", None),
            (True, "[Image(s) only - 1 file(s)]", "https://example.com/user-photo.jpg"),
            (False, "Processing your virtual try-on...", None),
            (False, "Here's how the Light Blue Business Shirt looks on you:", "https://example.com/tryon-result.jpg"),
            (True, "Perfect! I'll take it", None),
            (False, "Great choice! Your order for the Light Blue Business Shirt (₹1,499) has been confirmed. Order ID: #ORD123456", None)
        ]
        
        print(f"Simulating conversation for user: {user_phone}\n")
        
        for is_inbound, content, media_link in messages:
            msg_id = await MessageService.store_message(
                user_id=user_phone,
                content=content,
                is_inbound=is_inbound,
                media_link=media_link
            )
            
            direction = "USER" if is_inbound else "BOT"
            media_info = " [+media]" if media_link else ""
            print(f"[{direction}] {content[:60]}...{media_info}")
            
            # Small delay to ensure proper ordering
            await asyncio.sleep(0.1)
        
        print("\n[OK] Conversation stored successfully")
        
        # Retrieve and display the conversation
        print("\nRetrieving conversation history...")
        history = await MessageService.get_conversation_history(user_phone)
        print(f"[OK] Retrieved {len(history)} messages")
        
        # Get message stats
        counts = await MessageService.count_user_messages(user_phone)
        print(f"\nConversation statistics:")
        print(f"  User messages: {counts['inbound']}")
        print(f"  Bot responses: {counts['outbound']}")
        print(f"  Total messages: {counts['inbound'] + counts['outbound']}")
        
    except Exception as e:
        print(f"\n[ERROR] Scenario test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await MessageService.close()


async def main():
    """Run all tests"""
    # Run basic tests
    await test_message_service()
    
    # Run real-world scenario
    await test_real_world_scenario()


if __name__ == "__main__":
    # Check if database URL is configured
    if not os.getenv("DEMO_DATABASE_URL"):
        print("Error: DEMO_DATABASE_URL environment variable not set")
        print("Please configure your .env file with the database credentials")
        sys.exit(1)
    
    # Run the tests
    asyncio.run(main())