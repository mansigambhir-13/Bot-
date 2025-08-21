#!/usr/bin/env python3
"""
Test if image URLs are accessible
"""
import asyncio
import httpx

async def test_url_accessibility():
    """Test if URLs are publicly accessible"""
    urls = [
        "https://via.placeholder.com/300x300.png",
        "https://objectstore.e2enetworks.net/cloths-data/clothes/DRS003.jpg"
    ]
    
    async with httpx.AsyncClient() as client:
        for url in urls:
            print(f"\n🔍 Testing URL: {url}")
            
            try:
                # Try HEAD request first
                response = await client.head(url, follow_redirects=True)
                print(f"HEAD Status: {response.status_code}")
                print(f"Content-Type: {response.headers.get('content-type', 'Not specified')}")
                
                # Try GET request
                response = await client.get(url, follow_redirects=True)
                print(f"GET Status: {response.status_code}")
                print(f"Content-Length: {len(response.content)} bytes")
                
                if response.status_code == 200:
                    print("✅ URL is publicly accessible")
                else:
                    print("❌ URL is not accessible")
                    
            except Exception as e:
                print(f"❌ Error accessing URL: {e}")

async def test_enablex_api_requirements():
    """Check EnableX API requirements for images"""
    print("\n📋 EnableX WhatsApp API Image Requirements:")
    print("- Image must be publicly accessible (no auth required)")
    print("- Supported formats: JPG, JPEG, PNG")
    print("- Maximum file size: 5MB")
    print("- URL must be HTTPS")
    print("- URL should not have query parameters that expire")

if __name__ == "__main__":
    asyncio.run(test_url_accessibility())
    asyncio.run(test_enablex_api_requirements())