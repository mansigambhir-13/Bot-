#!/usr/bin/env python3
"""
Script to upload images to Azure Blob Storage with public access
"""

import os
import asyncio
import httpx
from azure.storage.blob import BlobServiceClient, BlobClient, ContainerClient, PublicAccess, ContentSettings
from dotenv import load_dotenv
import urllib.parse
from datetime import datetime

# Load environment variables
load_dotenv()

# Image URLs to upload
IMAGE_URLS = [
    # Flickr fabric images
    {
        "url": "https://live.staticflickr.com/4365/37082384235_4a13ad564a_6k.jpg",
        "name": "fabric_pattern_1.jpg",
        "description": "Beautiful fabric pattern showcasing intricate design details"
    },
    {
        "url": "https://live.staticflickr.com/4381/37082382265_b1f2be78d3_z.jpg",
        "name": "fabric_textile_2.jpg",
        "description": "Elegant textile with contemporary style and vibrant colors"
    },
    {
        "url": "https://live.staticflickr.com/4424/36686085310_226481b736_z.jpg",
        "name": "fabric_material_3.jpg",
        "description": "Premium quality material with exceptional craftsmanship"
    },
    # E2E clothing images
    {
        "url": "https://objectstore.e2enetworks.net/cloths-data/clothes/TSH001.jpg",
        "name": "tshirt_TSH001.jpg",
        "description": "Classic T-shirt design with comfortable fit and style"
    },
    {
        "url": "https://objectstore.e2enetworks.net/cloths-data/clothes/SHT002.png",
        "name": "shirt_SHT002.png",
        "description": "Elegant shirt perfect for formal and casual occasions"
    },
    {
        "url": "https://objectstore.e2enetworks.net/cloths-data/clothes/DRS003.jpg",
        "name": "dress_DRS003.jpg",
        "description": "Stunning dress with contemporary design and premium fabric"
    }
]


async def download_image(url: str) -> bytes:
    """Download image from URL"""
    async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
        response = await client.get(url)
        if response.status_code == 200:
            return response.content
        else:
            raise Exception(f"Failed to download image from {url}: {response.status_code}")


def setup_azure_storage():
    """Setup Azure Blob Storage connection"""
    # Get Azure credentials from environment or prompt user
    connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    
    if not connection_string:
        print("\n🔧 Azure Storage Setup Required")
        print("-" * 50)
        print("You need an Azure Storage connection string.")
        print("You can find this in Azure Portal > Storage Account > Access Keys")
        print("\nExample format:")
        print("DefaultEndpointsProtocol=https;AccountName=myaccount;AccountKey=mykey;EndpointSuffix=core.windows.net")
        print("-" * 50)
        connection_string = input("\nEnter your Azure Storage connection string: ").strip()
        
        if not connection_string:
            raise ValueError("Azure Storage connection string is required")
        
        # Save to .env for future use
        save_to_env = input("\nSave to .env file for future use? (y/n): ").lower()
        if save_to_env == 'y':
            with open('.env', 'a') as f:
                f.write(f"\n# Azure Storage\nAZURE_STORAGE_CONNECTION_STRING={connection_string}\n")
            print("✅ Saved to .env file")
    
    return BlobServiceClient.from_connection_string(connection_string)


async def upload_images_to_azure():
    """Upload all images to Azure Blob Storage"""
    print("\n🚀 Starting Azure Blob Storage Upload")
    print("=" * 50)
    
    # Setup Azure Storage
    try:
        blob_service_client = setup_azure_storage()
        print("✅ Connected to Azure Storage")
    except Exception as e:
        print(f"❌ Failed to connect to Azure Storage: {str(e)}")
        return
    
    # Container name (you can change this)
    container_name = "clothing-images"
    
    # Create container if it doesn't exist
    try:
        container_client = blob_service_client.get_container_client(container_name)
        
        # Check if container exists
        try:
            container_client.get_container_properties()
            print(f"✅ Using existing container: {container_name}")
        except:
            # Create container with public access
            container_client = blob_service_client.create_container(
                container_name,
                public_access=PublicAccess.Blob  # Allow public read access to blobs
            )
            print(f"✅ Created new container: {container_name} (with public access)")
    
    except Exception as e:
        print(f"❌ Failed to setup container: {str(e)}")
        return
    
    # Upload each image
    uploaded_urls = []
    
    for idx, image_data in enumerate(IMAGE_URLS, 1):
        print(f"\n📸 Processing image {idx}/{len(IMAGE_URLS)}: {image_data['name']}")
        
        try:
            # Download image
            print(f"   ⬇️  Downloading from: {image_data['url'][:50]}...")
            image_content = await download_image(image_data['url'])
            print(f"   ✅ Downloaded ({len(image_content):,} bytes)")
            
            # Upload to Azure
            blob_name = image_data['name']
            blob_client = container_client.get_blob_client(blob_name)
            
            # Determine content type
            content_type = "image/jpeg"
            if blob_name.endswith('.png'):
                content_type = "image/png"
            elif blob_name.endswith('.jpg') or blob_name.endswith('.jpeg'):
                content_type = "image/jpeg"
            
            print(f"   ⬆️  Uploading to Azure as: {blob_name}")
            # Upload with content type
            from azure.storage.blob import ContentSettings
            blob_client.upload_blob(
                image_content, 
                overwrite=True,
                content_settings=ContentSettings(content_type=content_type)
            )
            
            # Get the public URL
            blob_url = blob_client.url
            print(f"   ✅ Uploaded successfully!")
            print(f"   🔗 Public URL: {blob_url}")
            
            uploaded_urls.append({
                "name": image_data['name'],
                "url": blob_url,
                "description": image_data['description']
            })
            
        except Exception as e:
            print(f"   ❌ Failed to process image: {str(e)}")
    
    # Summary
    print("\n" + "=" * 50)
    print(f"📊 Upload Summary")
    print(f"   Total images: {len(IMAGE_URLS)}")
    print(f"   Successfully uploaded: {len(uploaded_urls)}")
    print(f"   Failed: {len(IMAGE_URLS) - len(uploaded_urls)}")
    
    # Save URLs to file
    if uploaded_urls:
        output_file = f"azure_urls_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(output_file, 'w') as f:
            f.write("Azure Blob Storage URLs\n")
            f.write("=" * 50 + "\n\n")
            for item in uploaded_urls:
                f.write(f"Name: {item['name']}\n")
                f.write(f"Description: {item['description']}\n")
                f.write(f"URL: {item['url']}\n")
                f.write("-" * 30 + "\n")
        
        print(f"\n💾 URLs saved to: {output_file}")
    
    # Display all URLs
    print("\n🔗 Azure Blob URLs (with public access):")
    print("-" * 50)
    for item in uploaded_urls:
        print(f"\n{item['name']}:")
        print(f"  {item['url']}")
    
    return uploaded_urls


async def test_public_access(urls):
    """Test if the uploaded URLs are publicly accessible"""
    print("\n🧪 Testing public access...")
    print("-" * 50)
    
    async with httpx.AsyncClient() as client:
        for item in urls:
            try:
                response = await client.head(item['url'], follow_redirects=True)
                if response.status_code == 200:
                    print(f"✅ {item['name']}: Publicly accessible")
                else:
                    print(f"❌ {item['name']}: Not accessible (Status: {response.status_code})")
            except Exception as e:
                print(f"❌ {item['name']}: Error testing access - {str(e)}")


def main():
    """Main function"""
    print("🌐 Azure Blob Storage Image Uploader")
    print("=" * 50)
    print("This script will:")
    print("1. Download images from Flickr and E2E sources")
    print("2. Upload them to Azure Blob Storage")
    print("3. Set public access for WhatsApp sharing")
    print("4. Provide you with the new Azure URLs")
    print("-" * 50)
    
    # Check if user wants to proceed
    proceed = input("\nProceed with upload? (y/n): ").lower()
    if proceed != 'y':
        print("Cancelled.")
        return
    
    # Run the upload
    uploaded_urls = asyncio.run(upload_images_to_azure())
    
    # Test public access
    if uploaded_urls:
        test = input("\nTest public access to uploaded images? (y/n): ").lower()
        if test == 'y':
            asyncio.run(test_public_access(uploaded_urls))
    
    print("\n✅ Complete!")


if __name__ == "__main__":
    main()