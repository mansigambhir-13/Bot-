#!/usr/bin/env python3
"""
Test script to verify the image URL fix for virtual try-on
"""

import asyncio
import sys
import os
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.mcp.clothing_mcp_client import ClothingMCPClient


async def test_image_url_handling():
    """Test that uploaded image URLs are properly handled"""
    
    print("Testing Image URL Handling Fix...\n")
    
    # Initialize client
    client = ClothingMCPClient()
    await client.initialize()
    
    try:
        # Test 1: Simulate user uploading an image
        phone_number = "+918810757656"
        uploaded_image_url = f"https://objectstore.e2enetworks.net/cloths-data/user_images/918810757656_try_on_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        
        print(f"Test 1: User uploads image")
        print(f"Uploaded URL: {uploaded_image_url}")
        
        # Process the query with uploaded image
        response = await client.process_query(
            query="",  # No text, just image
            phone_number=phone_number,
            uploaded_images=[uploaded_image_url],
            request_id="test_001"
        )
        
        print(f"\nResponse: {response.get('text', 'No response')}\n")
        
        # Test 2: User sends text with image
        print(f"Test 2: User uploads image with text")
        
        response = await client.process_query(
            query="This is my photo i want to try the selected clothes",
            phone_number=phone_number,
            uploaded_images=[uploaded_image_url],
            request_id="test_002"
        )
        
        print(f"\nResponse: {response.get('text', 'No response')}\n")
        
        # Test 3: Verify session context includes uploaded images
        print("Test 3: Check session context generation")
        
        session_context = await client._get_session_context(
            phone_number, 
            [uploaded_image_url]
        )
        
        print(f"Session Context:\n{session_context}\n")
        
        # Verify the context includes the uploaded image URL
        if uploaded_image_url in session_context:
            print("✓ Uploaded image URL is correctly included in session context")
        else:
            print("✗ Uploaded image URL is NOT in session context!")
            
        # Verify no encoding is happening
        if "download" not in session_context.lower() and "encode" not in session_context.lower():
            print("✓ No image download/encoding references in context")
        else:
            print("✗ Found download/encode references in context!")
            
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await client.close()
        print("\nTest completed!")


if __name__ == "__main__":
    asyncio.run(test_image_url_handling())