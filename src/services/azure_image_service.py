import os
import io
from typing import Optional, Dict, Any
from azure.storage.blob import BlobServiceClient, ContentSettings
from PIL import Image
import structlog
from datetime import datetime
import json


logger = structlog.get_logger()


class AzureImageService:
    """Service for handling image storage and processing with Azure Blob Storage"""
    
    def __init__(self):
        # Azure configuration
        self.connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        if not self.connection_string:
            raise ValueError("AZURE_STORAGE_CONNECTION_STRING environment variable is required")
        
        # Initialize BlobServiceClient
        self.blob_service_client = BlobServiceClient.from_connection_string(self.connection_string)
        
        # Container names
        self.user_images_container = os.getenv("AZURE_USER_IMAGES_CONTAINER", "user-images")
        self.clothes_container = os.getenv("AZURE_CLOTHES_CONTAINER", "clothing-images")
        self.tryon_results_container = os.getenv("AZURE_TRYON_RESULTS_CONTAINER", "tryon-results")
        
        # Ensure containers exist with public access
        self._ensure_containers()
        
        # Log configuration
        logger.info("AzureImageService initialized",
                   user_container=self.user_images_container,
                   clothes_container=self.clothes_container,
                   tryon_container=self.tryon_results_container)
    
    def _ensure_containers(self):
        """Ensure all containers exist with public blob access"""
        from azure.storage.blob import PublicAccess
        
        containers = [
            self.user_images_container,
            self.clothes_container,
            self.tryon_results_container
        ]
        
        for container_name in containers:
            try:
                container_client = self.blob_service_client.get_container_client(container_name)
                # Check if container exists
                try:
                    container_client.get_container_properties()
                    logger.info(f"Container exists: {container_name}")
                except:
                    # Create container with public access
                    container_client = self.blob_service_client.create_container(
                        container_name,
                        public_access=PublicAccess.Blob
                    )
                    logger.info(f"Created container with public access: {container_name}")
            except Exception as e:
                logger.error(f"Error ensuring container {container_name}: {e}")
    
    async def upload_image(self, image_data: bytes, key: str, container_type: str = "user") -> str:
        """Upload image to Azure Blob Storage with public access and return URL"""
        try:
            # Determine container based on image type
            if container_type == "user":
                container_name = self.user_images_container
            elif container_type == "clothes":
                container_name = self.clothes_container
            elif container_type == "tryon_result":
                container_name = self.tryon_results_container
            else:
                container_name = self.user_images_container
            
            # Get container client
            container_client = self.blob_service_client.get_container_client(container_name)
            blob_client = container_client.get_blob_client(key)
            
            # Determine content type
            content_type = "image/jpeg"
            if key.lower().endswith('.png'):
                content_type = "image/png"
            elif key.lower().endswith('.webp'):
                content_type = "image/webp"
            
            # Upload with content settings for proper MIME type
            blob_client.upload_blob(
                image_data,
                overwrite=True,
                content_settings=ContentSettings(content_type=content_type)
            )
            
            # Get the public URL
            url = blob_client.url
            
            logger.info("Image uploaded to Azure with public access", 
                       key=key, 
                       container=container_name,
                       url=url)
            return url
            
        except Exception as e:
            logger.error("Azure image upload failed", 
                        key=key, 
                        container=container_name,
                        error=str(e))
            raise
    
    async def upload_user_image(self, phone_number: str, image_data: bytes) -> str:
        """Upload user image with standardized naming"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        # Remove + from phone number to avoid URL encoding issues
        safe_phone = phone_number.replace("+", "")
        # Create key with user_images prefix
        key = f"user_images/{safe_phone}_try_on_{timestamp}.jpg"
        return await self.upload_image(image_data, key, container_type="user")
    
    async def upload_clothes_image(self, sku: str, image_data: bytes) -> str:
        """Upload clothing image with SKU-based naming"""
        key = f"clothes/{sku}.jpg"
        return await self.upload_image(image_data, key, container_type="clothes")
    
    async def upload_tryon_result(self, phone_number: str, image_data: bytes) -> str:
        """Upload try-on result image"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        # Remove + from phone number to avoid URL encoding issues
        safe_phone = phone_number.replace("+", "")
        # Create key with tryon_results prefix
        key = f"tryon_results/{safe_phone}_result_{timestamp}.jpg"
        return await self.upload_image(image_data, key, container_type="tryon_result")
    
    async def download_image(self, url: str) -> Optional[bytes]:
        """Download image from URL (can be Azure or any HTTP URL)"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
                if response.status_code == 200:
                    return response.content
                else:
                    logger.error(f"Failed to download image: HTTP {response.status_code}")
                    return None
        except Exception as e:
            logger.error("Image download failed", url=url, error=str(e))
            return None
    
    async def download_from_blob(self, key: str, container_type: str = "user") -> Optional[bytes]:
        """Download image from Azure Blob Storage"""
        try:
            # Determine container
            if container_type == "user":
                container_name = self.user_images_container
            elif container_type == "clothes":
                container_name = self.clothes_container
            elif container_type == "tryon_result":
                container_name = self.tryon_results_container
            else:
                container_name = self.user_images_container
            
            # Get blob client
            container_client = self.blob_service_client.get_container_client(container_name)
            blob_client = container_client.get_blob_client(key)
            
            # Download blob
            download_stream = blob_client.download_blob()
            data = download_stream.readall()
            return data
            
        except Exception as e:
            logger.error("Azure blob download failed", key=key, container=container_name, error=str(e))
            return None
    
    async def validate_image(self, image_data: bytes) -> Dict[str, Any]:
        """Validate image for try-on processing"""
        try:
            img = Image.open(io.BytesIO(image_data))
            
            # Check image properties
            width, height = img.size
            format = img.format
            
            # Validation rules
            min_size = 512
            max_size = 4096
            valid_formats = ['JPEG', 'PNG', 'WEBP']
            
            is_valid = (
                width >= min_size and height >= min_size and
                width <= max_size and height <= max_size and
                format in valid_formats
            )
            
            return {
                "valid": is_valid,
                "width": width,
                "height": height,
                "format": format,
                "message": "Valid image" if is_valid else f"Image must be {min_size}x{min_size} to {max_size}x{max_size} pixels in JPEG/PNG format"
            }
            
        except Exception as e:
            logger.error("Image validation failed", error=str(e))
            return {
                "valid": False,
                "message": f"Invalid image: {str(e)}"
            }
    
    async def resize_image(self, image_data: bytes, max_size: int = 1024, quality: int = 85) -> bytes:
        """Resize and optimize image for WhatsApp compatibility"""
        try:
            img = Image.open(io.BytesIO(image_data))
            
            # Convert RGBA to RGB if necessary
            if img.mode in ('RGBA', 'LA', 'P'):
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                rgb_img.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = rgb_img
            
            # Calculate new size
            img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            # Save to bytes with optimization
            output = io.BytesIO()
            img.save(output, format='JPEG', quality=quality, optimize=True)
            output.seek(0)
            
            optimized_data = output.read()
            logger.info("Image optimized", 
                       original_size=len(image_data),
                       optimized_size=len(optimized_data),
                       quality=quality)
            
            return optimized_data
            
        except Exception as e:
            logger.error("Image resize failed", error=str(e))
            raise
    
    async def verify_public_access(self, url: str) -> bool:
        """Verify if the URL is publicly accessible"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.head(url, follow_redirects=True, timeout=10.0)
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Public access check failed: {e}")
            return False


# Backward compatibility - create a wrapper that uses Azure
class ImageService(AzureImageService):
    """Wrapper class for backward compatibility"""
    
    def __init__(self):
        # Check if Azure is configured
        if os.getenv("USE_AZURE_STORAGE", "true").lower() == "true" and os.getenv("AZURE_STORAGE_CONNECTION_STRING"):
            super().__init__()
            logger.info("ImageService using Azure Blob Storage backend")
        else:
            # Fall back to original S3/E2E implementation
            logger.warning("Azure not configured, falling back to S3/E2E implementation")
            # Import and use original implementation
            from .image_service_s3 import S3ImageService
            self.__class__ = S3ImageService
            S3ImageService.__init__(self)