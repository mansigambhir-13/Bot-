#!/usr/bin/env python3
"""
Test image optimization for WhatsApp compatibility
"""
import asyncio
import os
import sys
from pathlib import Path
import httpx
from PIL import Image
import io

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.tryon_service import TryOnService
from src.services.image_service import ImageService


async def test_image_optimization():
    """Test image optimization functionality"""
    
    print("🧪 Testing Image Optimization for WhatsApp")
    print("=" * 60)
    
    service = TryOnService()
    
    # Test with a large sample image
    test_url = "https://storage.googleapis.com/falserverless/catvton/result_demo.jpg"
    
    async with httpx.AsyncClient() as client:
        response = await client.get(test_url)
        original_data = response.content
        
    print(f"✅ Downloaded test image: {len(original_data)} bytes")
    
    # Open original image to check dimensions
    original_img = Image.open(io.BytesIO(original_data))
    print(f"   Original dimensions: {original_img.width}x{original_img.height}")
    print(f"   Original format: {original_img.format}")
    print(f"   Original mode: {original_img.mode}")
    
    # Test optimization
    print("\n🔄 Optimizing image...")
    optimized_data = await service._optimize_image_for_whatsapp(original_data)
    
    # Check optimized image
    optimized_img = Image.open(io.BytesIO(optimized_data))
    print(f"✅ Optimized image: {len(optimized_data)} bytes")
    print(f"   Optimized dimensions: {optimized_img.width}x{optimized_img.height}")
    print(f"   Optimized format: {optimized_img.format}")
    print(f"   Size reduction: {round((1 - len(optimized_data)/len(original_data)) * 100, 1)}%")
    
    # Test WhatsApp compatibility
    print("\n📱 WhatsApp Compatibility Check:")
    if len(optimized_data) < 700000:  # 700KB threshold
        print("   ✅ Image size is optimized for WhatsApp display")
    else:
        print("   ⚠️  Image may still be too large for reliable WhatsApp display")
    
    # Save test images for manual inspection
    test_dir = Path("test_output")
    test_dir.mkdir(exist_ok=True)
    
    with open(test_dir / "original.jpg", "wb") as f:
        f.write(original_data)
    
    with open(test_dir / "optimized.jpg", "wb") as f:
        f.write(optimized_data)
    
    print(f"\n💾 Test images saved to {test_dir}/")
    print("   - original.jpg")
    print("   - optimized.jpg")
    
    await service.__aexit__(None, None, None)


async def test_various_sizes():
    """Test optimization with various image sizes"""
    
    print("\n🔬 Testing Various Image Sizes")
    print("=" * 60)
    
    service = TryOnService()
    
    # Create test images of various sizes
    test_cases = [
        (512, 512, "Small"),
        (1024, 1024, "Medium"),
        (2048, 2048, "Large"),
        (4096, 4096, "Extra Large")
    ]
    
    for width, height, label in test_cases:
        # Create test image
        img = Image.new('RGB', (width, height), color='blue')
        
        # Add some content to make it more realistic
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        for i in range(0, width, 100):
            draw.line([(i, 0), (i, height)], fill='white', width=2)
        for i in range(0, height, 100):
            draw.line([(0, i), (width, i)], fill='white', width=2)
        
        # Save to bytes
        output = io.BytesIO()
        img.save(output, format='JPEG', quality=95)
        original_data = output.getvalue()
        
        # Optimize
        optimized_data = await service._optimize_image_for_whatsapp(original_data)
        
        print(f"\n{label} ({width}x{height}):")
        print(f"  Original: {len(original_data):,} bytes")
        print(f"  Optimized: {len(optimized_data):,} bytes")
        print(f"  Reduction: {round((1 - len(optimized_data)/len(original_data)) * 100, 1)}%")
        
        # Check final dimensions
        opt_img = Image.open(io.BytesIO(optimized_data))
        print(f"  Final size: {opt_img.width}x{opt_img.height}")
    
    await service.__aexit__(None, None, None)


if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    asyncio.run(test_image_optimization())
    asyncio.run(test_various_sizes())