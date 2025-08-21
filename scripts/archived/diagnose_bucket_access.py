#!/usr/bin/env python3
"""
Diagnose E2E bucket access issues and provide solutions
"""

import os
import sys
import asyncio
import aioboto3
import httpx
from typing import List

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def list_accessible_buckets():
    """List all buckets accessible with current credentials"""
    
    print("🔍 Checking Bucket Access with Current Credentials")
    print("="*60)
    
    access_key = os.getenv("E2E_ACCESS_KEY") or os.getenv("S3_ACCESS_KEY_ID")
    secret_key = os.getenv("E2E_SECRET_KEY") or os.getenv("S3_SECRET_ACCESS_KEY")
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    
    print(f"🔗 Endpoint: {endpoint_url}")
    print(f"🔑 Access Key: {access_key[:8]}...{access_key[-4:] if access_key else 'None'}")
    print()
    
    if not all([access_key, secret_key, endpoint_url]):
        print("❌ Missing credentials")
        return []
    
    session = aioboto3.Session(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name='us-east-1'
    )
    
    accessible_buckets = []
    
    async with session.client('s3', endpoint_url=endpoint_url) as s3:
        try:
            # List all buckets
            response = await s3.list_buckets()
            buckets = response.get('Buckets', [])
            
            if not buckets:
                print("📦 No buckets found or no list permission")
                return []
            
            print(f"📦 Found {len(buckets)} buckets:")
            
            for bucket in buckets:
                bucket_name = bucket['Name']
                creation_date = bucket.get('CreationDate', 'Unknown')
                
                # Test access to each bucket
                try:
                    await s3.head_bucket(Bucket=bucket_name)
                    access_status = "✅ Accessible"
                    accessible_buckets.append(bucket_name)
                except Exception as e:
                    access_status = f"❌ Access Denied: {e}"
                
                print(f"   {bucket_name} (Created: {creation_date}) - {access_status}")
            
            return accessible_buckets
            
        except Exception as e:
            print(f"❌ Failed to list buckets: {e}")
            return []


async def test_bucket_variations():
    """Test different possible bucket names"""
    
    print("\n🎯 Testing Possible Bucket Names")
    print("="*60)
    
    access_key = os.getenv("E2E_ACCESS_KEY") or os.getenv("S3_ACCESS_KEY_ID")
    secret_key = os.getenv("E2E_SECRET_KEY") or os.getenv("S3_SECRET_ACCESS_KEY")
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    
    # Possible bucket name variations
    possible_names = [
        "cloths-data",
        "clothsdata", 
        "cloths_data",
        "cloth-data",
        "clothing-data",
        "clothes-data",
        "clothes_data",
        "osho-cloths",
        "osho-clothes",
        "osho-public"
    ]
    
    session = aioboto3.Session(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name='us-east-1'
    )
    
    accessible_public_buckets = []
    
    async with session.client('s3', endpoint_url=endpoint_url) as s3:
        for bucket_name in possible_names:
            try:
                await s3.head_bucket(Bucket=bucket_name)
                
                # Test if it's publicly accessible
                test_url = f"{endpoint_url}/{bucket_name}"
                try:
                    async with httpx.AsyncClient() as client:
                        response = await client.get(test_url, timeout=5.0)
                        if response.status_code in [200, 403]:  # 403 might mean bucket exists but empty
                            public_status = "🌐 Public"
                            accessible_public_buckets.append(bucket_name)
                        else:
                            public_status = "🔒 Private"
                except:
                    public_status = "❓ Unknown"
                
                print(f"✅ {bucket_name} - Accessible & {public_status}")
                
            except Exception as e:
                error_code = str(e)
                if "403" in error_code:
                    print(f"❌ {bucket_name} - Access Denied (may exist but no permission)")
                elif "404" in error_code:
                    print(f"⚪ {bucket_name} - Does not exist")
                else:
                    print(f"❌ {bucket_name} - Error: {error_code}")
    
    return accessible_public_buckets


async def test_public_url_access():
    """Test if the public URL actually works"""
    
    print("\n🌐 Testing Public URL Access")
    print("="*60)
    
    test_urls = [
        "https://objectstore.e2enetworks.net/cloths-data/",
        "https://objectstore.e2enetworks.net/cloths-data/test.txt",
        "https://objectstore.e2enetworks.net/clothsdata/",
        "https://objectstore.e2enetworks.net/clothes-data/",
    ]
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        for url in test_urls:
            try:
                response = await client.get(url)
                if response.status_code == 200:
                    print(f"✅ {url} - Accessible")
                elif response.status_code == 403:
                    print(f"🔒 {url} - Bucket exists but access denied")
                elif response.status_code == 404:
                    print(f"❌ {url} - Not found")
                else:
                    print(f"❓ {url} - HTTP {response.status_code}")
            except Exception as e:
                print(f"❌ {url} - Error: {e}")


async def create_alternative_solution():
    """Show how to create a folder in osho-data for public content"""
    
    print("\n💡 Alternative Solution: Use osho-data with Public Folder")
    print("="*60)
    
    print("Since you have access to 'osho-data' bucket, you can:")
    print()
    print("1. Create a 'public/' folder in osho-data")
    print("2. Upload clothing images there")
    print("3. Configure public access for that folder only")
    print()
    
    access_key = os.getenv("E2E_ACCESS_KEY") or os.getenv("S3_ACCESS_KEY_ID")
    secret_key = os.getenv("E2E_SECRET_KEY") or os.getenv("S3_SECRET_ACCESS_KEY")
    endpoint_url = os.getenv("E2E_ENDPOINT_URL") or os.getenv("S3_ENDPOINT_URL")
    
    session = aioboto3.Session(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name='us-east-1'
    )
    
    try:
        async with session.client('s3', endpoint_url=endpoint_url) as s3:
            # Create a test file in public folder
            test_key = "public/test.txt"
            test_content = b"This is a test file for public access"
            
            await s3.put_object(
                Bucket="osho-data",
                Key=test_key,
                Body=test_content,
                ContentType='text/plain',
                ACL='public-read'
            )
            
            test_url = f"{endpoint_url}/osho-data/{test_key}"
            print(f"✅ Created test file: {test_url}")
            
            # Test public access
            async with httpx.AsyncClient() as client:
                response = await client.get(test_url)
                if response.status_code == 200:
                    print("✅ Public access works in osho-data!")
                    print(f"\n🎯 Your clothing URLs would be:")
                    print(f"   https://objectstore.e2enetworks.net/osho-data/public/clothes/TSH001.jpg")
                else:
                    print(f"❌ Public access failed: HTTP {response.status_code}")
            
            # Clean up
            await s3.delete_object(Bucket="osho-data", Key=test_key)
            
    except Exception as e:
        print(f"❌ Test failed: {e}")


def show_solutions():
    """Show possible solutions"""
    
    print("\n🔧 Possible Solutions")
    print("="*60)
    
    print("Option 1: Fix cloths-data bucket access")
    print("   - Check if bucket name is exactly 'cloths-data'")
    print("   - Verify your E2E account has access to this bucket")
    print("   - Contact E2E support to grant access")
    print()
    
    print("Option 2: Use osho-data with public folder")
    print("   - Create 'public/clothes/' folder in osho-data")
    print("   - Upload images there with public-read ACL")
    print("   - URLs: https://objectstore.e2enetworks.net/osho-data/public/clothes/...")
    print()
    
    print("Option 3: Use Cloudinary (external service)")
    print("   - Sign up at cloudinary.com (free)")
    print("   - Always public URLs")
    print("   - Automatic image optimization")
    print()
    
    print("Option 4: Contact E2E Support")
    print("   - Ask them to:")
    print("   - Create cloths-data bucket with your credentials")
    print("   - Enable public download access")
    print("   - Grant your account full access")


if __name__ == "__main__":
    # Fix for Windows console encoding
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    async def main():
        accessible_buckets = await list_accessible_buckets()
        public_buckets = await test_bucket_variations()
        await test_public_url_access()
        
        if "osho-data" in accessible_buckets:
            print("\n💡 Since you have access to osho-data, testing alternative...")
            await create_alternative_solution()
        
        show_solutions()
        
        if public_buckets:
            print(f"\n✅ Found accessible public buckets: {', '.join(public_buckets)}")
            print("You can use any of these for your clothing images!")
        else:
            print("\n⚠️  No accessible public buckets found.")
            print("Recommend using osho-data with public folder or contacting E2E support.")
    
    asyncio.run(main())