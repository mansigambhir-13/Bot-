#!/usr/bin/env python3
"""
Test the virtual try-on service
"""
import asyncio
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.tryon_service import TryOnService


async def test_tryon():
    """Test virtual try-on with sample images"""
    
    # Sample images from CatVTON examples
    human_image = "https://storage.googleapis.com/falserverless/catvton/man5.jpg"
    garment_image = "https://storage.googleapis.com/falserverless/catvton/tshirt.jpg"
    
    # Check if we have FAL_KEY
    if not os.getenv("FAL_KEY"):
        print("❌ FAL_KEY not set in environment variables")
        print("   Set FAL_KEY in .env file to test try-on service")
        print("   Get your key at: https://fal.ai/dashboard/keys")
        return
    
    print("✅ Using CatVTON API")
    try:
        service = TryOnService()
    except ValueError as e:
        print(f"❌ {e}")
        return
    
    print("\n🎯 Testing virtual try-on...")
    print(f"Human image: {human_image}")
    print(f"Garment image: {garment_image}")
    print(f"Category: tshirt (will map to 'upper')")
    
    try:
        result = await service.process_tryon(
            user_image_url=human_image,
            product_image_url=garment_image,
            category="tshirt"
        )
        
        if result["success"]:
            print("\n✅ Try-on successful!")
            print(f"Generated image: {result['generated_image_url']}")
            print(f"Processing time: {result.get('processing_time', 'N/A')}s")
        else:
            print(f"\n❌ Try-on failed: {result['error']}")
            
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
    finally:
        await service.__aexit__(None, None, None)


async def test_category_mapping():
    """Test category mapping"""
    service = TryOnService()
    
    print("\n📋 Category Mapping Test:")
    categories = ["tshirt", "jacket", "pants", "dress", "unknown"]
    
    for cat in categories:
        cloth_type = service._map_category_to_cloth_type(cat)
        print(f"  {cat} → {cloth_type}")


if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    print("🧪 Virtual Try-On Service Test")
    print("=" * 40)
    
    # Run tests
    asyncio.run(test_category_mapping())
    asyncio.run(test_tryon())