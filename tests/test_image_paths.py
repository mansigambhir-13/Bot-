#!/usr/bin/env python3
"""
Test script to verify image upload paths and accessibility
"""

import os
import sys
import asyncio
import httpx
from datetime import datetime

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.services.image_service import ImageService
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def test_image_paths():
    """Test all image upload paths"""
    
    print("🧪 Testing Image Upload Paths")
    print("="*60)
    
    image_service = ImageService()
    
    # Create a test image
    from PIL import Image
    import io
    
    # Test data
    test_phone = "+918810757656"
    test_results = []
    
    # Test 1: User image upload
    print("\n1. Testing user image upload...")
    img = Image.new('RGB', (300, 200), color='blue')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='JPEG')
    
    try:
        user_url = await image_service.upload_user_image(test_phone, img_bytes.getvalue())
        print(f"✅ User image URL: {user_url}")
        
        # Test accessibility
        async with httpx.AsyncClient() as client:
            response = await client.head(user_url, timeout=5.0)
            if response.status_code == 200:
                print("✅ User image is publicly accessible")
            else:
                print(f"❌ User image returned status: {response.status_code}")
        
        test_results.append(("User Image", user_url, response.status_code == 200))
    except Exception as e:
        print(f"❌ User image upload failed: {e}")
        test_results.append(("User Image", None, False))
    
    # Test 2: Try-on result upload
    print("\n2. Testing try-on result upload...")
    img = Image.new('RGB', (768, 1024), color='green')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='JPEG')
    
    try:
        result_url = await image_service.upload_tryon_result(test_phone, img_bytes.getvalue())
        print(f"✅ Try-on result URL: {result_url}")
        
        # Test accessibility
        async with httpx.AsyncClient() as client:
            response = await client.head(result_url, timeout=5.0)
            if response.status_code == 200:
                print("✅ Try-on result is publicly accessible")
            else:
                print(f"❌ Try-on result returned status: {response.status_code}")
        
        test_results.append(("Try-on Result", result_url, response.status_code == 200))
    except Exception as e:
        print(f"❌ Try-on result upload failed: {e}")
        test_results.append(("Try-on Result", None, False))
    
    # Test 3: Clothing image (for comparison)
    print("\n3. Testing clothing image path (for comparison)...")
    test_sku = f"TEST{datetime.now().strftime('%H%M%S')}"
    img = Image.new('RGB', (400, 600), color='red')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='JPEG')
    
    try:
        clothes_url = await image_service.upload_clothes_image(test_sku, img_bytes.getvalue())
        print(f"✅ Clothing image URL: {clothes_url}")
        
        # Test accessibility
        async with httpx.AsyncClient() as client:
            response = await client.head(clothes_url, timeout=5.0)
            if response.status_code == 200:
                print("✅ Clothing image is publicly accessible")
            else:
                print(f"❌ Clothing image returned status: {response.status_code}")
        
        test_results.append(("Clothing Image", clothes_url, response.status_code == 200))
    except Exception as e:
        print(f"❌ Clothing image upload failed: {e}")
        test_results.append(("Clothing Image", None, False))
    
    # Summary
    print("\n" + "="*60)
    print("📊 Test Summary:")
    print("-"*60)
    for test_type, url, success in test_results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{test_type}: {status}")
        if url:
            print(f"   URL: {url}")
    
    # Check URL patterns
    print("\n🔍 URL Pattern Analysis:")
    for test_type, url, _ in test_results:
        if url:
            if "user_images/" in url:
                print(f"✅ {test_type} has correct 'user_images/' prefix")
            elif "tryon_results/" in url:
                print(f"✅ {test_type} has correct 'tryon_results/' prefix")
            elif "clothes/" in url:
                print(f"✅ {test_type} has correct 'clothes/' prefix")
            else:
                print(f"⚠️  {test_type} missing expected prefix")


if __name__ == "__main__":
    asyncio.run(test_image_paths())