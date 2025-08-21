import os
import base64
import httpx
import asyncio
import io
from typing import Dict, Any, Optional
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential
import fal_client
from PIL import Image
from src.services.image_service import ImageService


logger = structlog.get_logger()


class TryOnService:
    """Service for handling virtual try-on requests using CatVTON API"""
    
    def __init__(self):
        self.fal_key = os.getenv("FAL_KEY")
        if not self.fal_key:
            raise ValueError("FAL_KEY environment variable is required for try-on service")
        fal_client.api_key = self.fal_key
        self.client = httpx.AsyncClient(timeout=60.0)
        self.image_service = ImageService()
    
    def _map_category_to_cloth_type(self, category: str) -> str:
        """Map our category to CatVTON cloth types"""
        category_mapping = {
            "tshirt": "upper",
            "shirt": "upper",
            "top": "upper",
            "blouse": "upper",
            "jacket": "outer",
            "coat": "outer",
            "pants": "lower",
            "jeans": "lower",
            "skirt": "lower",
            "dress": "overall",
            "jumpsuit": "overall"
        }
        return category_mapping.get(category.lower(), "upper")
    
    async def _optimize_image_for_whatsapp(self, image_data: bytes) -> bytes:
        """Optimize image for WhatsApp display (reduce size to ~300KB)"""
        try:
            # Open image
            img = Image.open(io.BytesIO(image_data))
            original_size = len(image_data)
            
            # Convert RGBA to RGB if needed
            if img.mode in ('RGBA', 'LA', 'P'):
                # Create white background
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Calculate new dimensions (max 1024px on longest side)
            max_dimension = 1024
            width, height = img.size
            
            if width > max_dimension or height > max_dimension:
                if width > height:
                    new_width = max_dimension
                    new_height = int(height * (max_dimension / width))
                else:
                    new_height = max_dimension
                    new_width = int(width * (max_dimension / height))
                
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                logger.info(f"Resized image from {width}x{height} to {new_width}x{new_height}")
            
            # Save with optimization
            output = io.BytesIO()
            img.save(output, format='JPEG', quality=85, optimize=True)
            optimized_data = output.getvalue()
            
            optimized_size = len(optimized_data)
            reduction_pct = ((original_size - optimized_size) / original_size) * 100
            
            logger.info(f"Image optimization complete", 
                       original_size=original_size,
                       optimized_size=optimized_size,
                       reduction_pct=f"{reduction_pct:.1f}%")
            
            return optimized_data
            
        except Exception as e:
            logger.error(f"Image optimization failed: {e}")
            # Return original if optimization fails
            return image_data
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def process_tryon(
        self,
        user_image_url: str,
        product_image_url: str,
        category: str = "upper",
        phone_number: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process virtual try-on request using CatVTON and store result in S3"""
        try:
            # Use fal.ai CatVTON API
            cloth_type = self._map_category_to_cloth_type(category)
            
            # Run async fal client in thread
            result = await asyncio.to_thread(
                fal_client.subscribe,
                "fal-ai/cat-vton",
                arguments={
                    "human_image_url": user_image_url,
                    "garment_image_url": product_image_url,
                    "cloth_type": cloth_type,
                    "num_inference_steps": 30,
                    "guidance_scale": 2.5
                },
                with_logs=True
            )
            
            if result and "image" in result:
                generated_url = result["image"]["url"]
                
                # Download and store the generated image in S3
                if phone_number:
                    try:
                        # Download the generated image
                        async with self.client as client:
                            response = await client.get(generated_url)
                            if response.status_code == 200:
                                # Optimize image for WhatsApp
                                optimized_image_data = await self._optimize_image_for_whatsapp(response.content)
                                
                                # Upload to S3 with public access
                                s3_url = await self.image_service.upload_tryon_result(
                                    phone_number,
                                    optimized_image_data
                                )
                                logger.info("Try-on result stored in S3", 
                                           phone=phone_number,
                                           s3_url=s3_url)
                                # Use S3 URL instead of temporary fal.ai URL
                                generated_url = s3_url
                    except Exception as e:
                        logger.error("Failed to store try-on result in S3", error=str(e))
                        # Continue with fal.ai URL if S3 upload fails
                
                return {
                    "success": True,
                    "generated_image_url": generated_url,
                    "processing_time": 0  # fal doesn't return processing time
                }
            else:
                return {
                    "success": False,
                    "error": "No image returned from API"
                }
                
        except Exception as e:
            logger.error("Try-on processing error", error=str(e))
            return {
                "success": False,
                "error": f"Try-on processing failed: {str(e)}"
            }
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
