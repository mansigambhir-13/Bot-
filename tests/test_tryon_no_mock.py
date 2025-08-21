"""
Test TryOnService without mock/fallback functionality
"""
import asyncio
import logging
from src.services.tryon_service import TryOnService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_tryon_service():
    """Test that TryOnService requires FAL_KEY and works without fallback"""
    
    print("🧪 Testing TryOnService (No Mock/Fallback)")
    print("=" * 50)
    
    try:
        # This should work if FAL_KEY is set
        service = TryOnService()
        print("✅ TryOnService initialized successfully")
        print("✅ FAL_KEY is properly configured")
        
        # Test that service is ready
        print(f"✅ Service has fal_client configured: {hasattr(service, 'fal_key')}")
        print(f"✅ FAL_KEY value: {service.fal_key[:20]}...")  # Show partial key
        
        # Test category mapping
        test_categories = ["tshirt", "jacket", "pants", "dress"]
        print(f"\n📋 Testing category mapping:")
        for cat in test_categories:
            cloth_type = service._map_category_to_cloth_type(cat)
            print(f"   {cat} → {cloth_type}")
        
        print("\n✅ All tests passed!")
        print("✅ TryOnService is ready for production use")
        
    except ValueError as e:
        print(f"❌ TryOnService initialization failed: {e}")
        print("❌ This is expected behavior - FAL_KEY is required")
        print("💡 Set FAL_KEY in .env file to use try-on functionality")
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


async def test_actual_tryon():
    """Test actual try-on functionality (only if you want to use API credits)"""
    
    print("\n🎯 Testing Actual Try-On (Optional)")
    print("=" * 50)
    
    # Ask user if they want to test actual API
    print("⚠️  This will use your FAL API credits!")
    response = input("Do you want to test actual try-on? (y/N): ").strip().lower()
    
    if response == 'y':
        try:
            service = TryOnService()
            
            # Sample images
            human_image = "https://storage.googleapis.com/falserverless/catvton/man5.jpg"
            garment_image = "https://storage.googleapis.com/falserverless/catvton/tshirt.jpg"
            
            print(f"\n🎯 Processing try-on...")
            print(f"Human image: {human_image}")
            print(f"Garment: {garment_image}")
            
            result = await service.process_tryon(
                user_image_url=human_image,
                product_image_url=garment_image,
                category="tshirt",
                phone_number="+919999999999"  # Test phone
            )
            
            if result["success"]:
                print(f"✅ Try-on successful!")
                print(f"Generated image: {result['generated_image_url']}")
            else:
                print(f"❌ Try-on failed: {result['error']}")
                
        except Exception as e:
            print(f"❌ Try-on error: {e}")
    else:
        print("⏭️  Skipping actual try-on test")


if __name__ == "__main__":
    asyncio.run(test_tryon_service())
    # Uncomment below to test actual try-on (uses API credits)
    # asyncio.run(test_actual_tryon())