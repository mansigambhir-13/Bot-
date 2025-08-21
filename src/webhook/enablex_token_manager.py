"""
EnableX Token Manager for Bearer Token Authentication
Handles token generation, caching, and auto-refresh for EnableX APIs
"""

import os
import time
import asyncio
import httpx
from typing import Optional, Dict
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger()


class EnableXTokenManager:
    """Manages Bearer tokens for EnableX API authentication"""
    
    def __init__(self):
        self.app_id = os.getenv("ENABLEX_APP_ID")
        self.app_key = os.getenv("ENABLEX_APP_KEY")
        self.token_url = "https://api.enablex.io/whatsapp/v1/token"
        
        # Token cache
        self._token: Optional[str] = None
        self._token_expiry: Optional[float] = None
        self._token_lock = asyncio.Lock()
        
        if not self.app_id or not self.app_key:
            raise ValueError("ENABLEX_APP_ID and ENABLEX_APP_KEY must be set")
    
    async def get_token(self) -> str:
        """Get valid Bearer token, generating new one if needed"""
        async with self._token_lock:
            # Check if we have a valid token
            if self._is_token_valid():
                return self._token
            
            # Generate new token
            return await self._generate_token()
    
    def _is_token_valid(self) -> bool:
        """Check if current token is still valid"""
        if not self._token or not self._token_expiry:
            return False
        
        # Add 5 minute buffer before expiry
        buffer_seconds = 300
        return time.time() < (self._token_expiry - buffer_seconds)
    
    async def _generate_token(self) -> str:
        """Generate new Bearer token from EnableX"""
        logger.info("Generating new EnableX Bearer token")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    self.token_url,
                    json={
                        "app_id": self.app_id,
                        "app_key": self.app_key
                    },
                    headers={
                        "Content-Type": "application/json"
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    self._token = data.get("token")
                    
                    # Handle expiry - could be Unix timestamp or seconds from now
                    expiry = data.get("expiry")
                    if expiry:
                        # If expiry is very large, it's likely a Unix timestamp
                        if expiry > 1000000000:
                            self._token_expiry = float(expiry)
                        else:
                            # Otherwise it's seconds from now
                            self._token_expiry = time.time() + float(expiry)
                    else:
                        # Default to 60 minutes if no expiry provided
                        self._token_expiry = time.time() + 3600
                    
                    logger.info("EnableX token generated successfully", 
                               expires_at=datetime.fromtimestamp(self._token_expiry).isoformat())
                    
                    return self._token
                else:
                    error_msg = f"Failed to generate token: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    raise Exception(error_msg)
                    
            except Exception as e:
                logger.error("Error generating EnableX token", error=str(e))
                raise
    
    def get_auth_headers(self) -> Dict[str, str]:
        """Get headers with Bearer token for API requests"""
        if not self._token:
            raise ValueError("No token available. Call get_token() first.")
        
        return {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json"
        }


# Singleton instance
_token_manager: Optional[EnableXTokenManager] = None


def get_token_manager() -> EnableXTokenManager:
    """Get singleton token manager instance"""
    global _token_manager
    if _token_manager is None:
        _token_manager = EnableXTokenManager()
    return _token_manager