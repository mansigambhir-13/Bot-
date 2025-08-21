#!/usr/bin/env python3
"""
Diagnose why try-on result images don't display in WhatsApp
"""

import os
import sys
import asyncio
import httpx
from urllib.parse import urlparse

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def check_image_details(url: str, label: str):
    """Check detailed information about an image URL"""
    print(f"\n🔍 Checking {label}")
    print(f"   URL: {url}")
    print("-" * 60)
    
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            # HEAD request first
            head_response = await client.head(url, timeout=10.0)
            print(f"   Status: {head_response.status_code}")
            
            # Get all headers
            print("   Headers:")
            important_headers = [
                'content-type', 'content-length', 'cache-control', 
                'etag', 'last-modified', 'access-control-allow-origin',
                'x-amz-acl', 'server'
            ]
            
            for header in important_headers:
                value = head_response.headers.get(header)
                if value:
                    print(f"     {header}: {value}")
            
            # GET request to check actual content
            if head_response.status_code == 200:
                get_response = await client.get(url, timeout=10.0)
                content_length = len(get_response.content)
                print(f"   Actual content size: {content_length} bytes")
                
                # Check if it's a valid image
                if get_response.content[:2] == b'\xff\xd8':
                    print("   ✅ Valid JPEG signature detected")
                elif get_response.content[:8] == b'\x89PNG\r\n\x1a\n':
                    print("   ✅ Valid PNG signature detected")
                else:
                    print("   ⚠️  Unknown image format")
                    print(f"   First 10 bytes: {get_response.content[:10]}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")


async def test_twilio_media_validation(image_url: str):
    """Test if Twilio can validate the media URL"""
    print(f"\n🔧 Testing Twilio media validation")
    print("-" * 60)
    
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    
    if not account_sid or not auth_token:
        print("❌ Twilio credentials not found")
        return
    
    # Twilio's media validator endpoint (undocumented but useful)
    validator_url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages/MediaValidator.json"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                validator_url,
                data={"MediaUrl": image_url},
                auth=(account_sid, auth_token),
                timeout=10.0
            )
            
            print(f"   Validation status: {response.status_code}")
            if response.status_code != 200:
                print(f"   Response: {response.text}")
    except Exception as e:
        print(f"   Note: Media validator endpoint might not be available: {e}")


async def compare_urls():
    """Compare working and non-working URLs"""
    
    # Example URLs from the logs
    working_url = "https://objectstore.e2enetworks.net/cloths-data/clothes/TSH001.jpg"
    not_working_url = "https://objectstore.e2enetworks.net/cloths-data/tryon_results/+918810757656_result_20250724_124540.jpg"
    
    print("🔬 WhatsApp Media Diagnostics")
    print("="*80)
    
    # Check working URL
    await check_image_details(working_url, "Working Clothing Image")
    
    # Check non-working URL
    await check_image_details(not_working_url, "Non-Working Try-On Result")
    
    # Test Twilio validation
    await test_twilio_media_validation(working_url)
    await test_twilio_media_validation(not_working_url)
    
    # Analyze differences
    print("\n📊 Analysis")
    print("="*80)
    print("Possible issues:")
    print("1. File naming: Try-on results have '+' in filename which might need encoding")
    print("2. Path depth: Try-on results are in a subdirectory")
    print("3. File size: Try-on results might be larger")
    print("4. Generation time: Longer generation might affect caching")
    print("\nRecommendations:")
    print("1. Try URL-encoding the '+' character in phone numbers")
    print("2. Use shorter filenames without special characters")
    print("3. Ensure consistent headers between clothing and try-on images")


if __name__ == "__main__":
    # Get URLs from command line or use defaults
    import argparse
    parser = argparse.ArgumentParser(description="Diagnose WhatsApp media issues")
    parser.add_argument("--working", help="Working image URL")
    parser.add_argument("--failing", help="Failing image URL")
    
    args = parser.parse_args()
    
    if args.working and args.failing:
        # Use provided URLs
        asyncio.run(check_image_details(args.working, "Working Image"))
        asyncio.run(check_image_details(args.failing, "Failing Image"))
    else:
        # Use default comparison
        asyncio.run(compare_urls())