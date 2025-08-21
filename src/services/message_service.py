import os
import asyncio
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
import asyncpg
import structlog

load_dotenv()

logger = structlog.get_logger()


class MessageService:
    """Service for storing messages in PostgreSQL database"""
    
    _pool: Optional[asyncpg.Pool] = None
    _initialized: bool = False
    
    @classmethod
    async def initialize(cls) -> None:
        """Initialize the database connection pool"""
        if cls._initialized:
            return
            
        try:
            # Get database URL from environment
            db_url = os.getenv("DEMO_DATABASE_URL")
            if not db_url:
                raise ValueError("DEMO_DATABASE_URL environment variable is required")
            
            # Connection pool configuration
            min_connections = int(os.getenv("DEMO_DB_MIN_CONNECTIONS", "1"))
            max_connections = int(os.getenv("DEMO_DB_MAX_CONNECTIONS", "5"))
            command_timeout = int(os.getenv("DEMO_DB_COMMAND_TIMEOUT", "60"))
            
            # Create connection pool
            cls._pool = await asyncpg.create_pool(
                db_url,
                min_size=min_connections,
                max_size=max_connections,
                command_timeout=command_timeout
            )
            
            cls._initialized = True
            logger.info("Message service initialized", 
                       min_connections=min_connections,
                       max_connections=max_connections)
            
        except Exception as e:
            logger.error("Failed to initialize message service", error=str(e))
            raise
    
    @classmethod
    async def close(cls) -> None:
        """Close the database connection pool"""
        if cls._pool:
            await cls._pool.close()
            cls._pool = None
            cls._initialized = False
            logger.info("Message service closed")
    
    @classmethod
    async def store_message(
        cls,
        user_id: str,
        content: str,
        is_inbound: bool,
        media_link: Optional[str] = None
    ) -> Optional[int]:
        """
        Store a message in the database
        
        Args:
            user_id: The user's phone number (normalized)
            content: The message content
            is_inbound: True for user messages, False for bot responses
            media_link: Optional URL to media attachment
            
        Returns:
            The ID of the stored message, or None if storage failed
        """
        if not cls._initialized:
            await cls.initialize()
        
        if not cls._pool:
            logger.error("Message service pool not initialized")
            return None
        
        try:
            # Prepare the query
            query = """
                INSERT INTO public.message 
                (user_id, content, is_inbound, timestamp, media_link, content_search)
                VALUES ($1, $2, $3, $4, $5, $6)
                RETURNING id
            """
            
            # Execute the query
            async with cls._pool.acquire() as connection:
                result = await connection.fetchval(
                    query,
                    user_id,
                    content,
                    is_inbound,
                    datetime.now(timezone.utc),  # Use UTC timestamp
                    media_link,
                    content  # content_search will be the same as content
                )
                
                logger.info("Message stored successfully",
                           message_id=result,
                           user_id=user_id,
                           is_inbound=is_inbound,
                           has_media=bool(media_link))
                
                return result
                
        except Exception as e:
            logger.error("Failed to store message",
                        error=str(e),
                        user_id=user_id,
                        is_inbound=is_inbound)
            return None
    
    @classmethod
    async def get_conversation_history(
        cls,
        user_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Retrieve conversation history for a user
        
        Args:
            user_id: The user's phone number
            limit: Maximum number of messages to retrieve
            
        Returns:
            List of messages ordered by timestamp (newest first)
        """
        if not cls._initialized:
            await cls.initialize()
        
        if not cls._pool:
            logger.error("Message service pool not initialized")
            return []
        
        try:
            query = """
                SELECT id, user_id, content, is_inbound, timestamp, media_link
                FROM public.message
                WHERE user_id = $1
                ORDER BY timestamp DESC
                LIMIT $2
            """
            
            async with cls._pool.acquire() as connection:
                rows = await connection.fetch(query, user_id, limit)
                
                messages = []
                for row in rows:
                    messages.append({
                        "id": row["id"],
                        "user_id": row["user_id"],
                        "content": row["content"],
                        "is_inbound": row["is_inbound"],
                        "timestamp": row["timestamp"].isoformat() if row["timestamp"] else None,
                        "media_link": row["media_link"]
                    })
                
                logger.info("Retrieved conversation history",
                           user_id=user_id,
                           message_count=len(messages))
                
                return messages
                
        except Exception as e:
            logger.error("Failed to retrieve conversation history",
                        error=str(e),
                        user_id=user_id)
            return []
    
    @classmethod
    async def count_user_messages(cls, user_id: str) -> Dict[str, int]:
        """
        Count messages for a user
        
        Args:
            user_id: The user's phone number
            
        Returns:
            Dictionary with inbound and outbound message counts
        """
        if not cls._initialized:
            await cls.initialize()
        
        if not cls._pool:
            logger.error("Message service pool not initialized")
            return {"inbound": 0, "outbound": 0}
        
        try:
            query = """
                SELECT is_inbound, COUNT(*) as count
                FROM public.message
                WHERE user_id = $1
                GROUP BY is_inbound
            """
            
            async with cls._pool.acquire() as connection:
                rows = await connection.fetch(query, user_id)
                
                counts = {"inbound": 0, "outbound": 0}
                for row in rows:
                    if row["is_inbound"]:
                        counts["inbound"] = row["count"]
                    else:
                        counts["outbound"] = row["count"]
                
                return counts
                
        except Exception as e:
            logger.error("Failed to count user messages",
                        error=str(e),
                        user_id=user_id)
            return {"inbound": 0, "outbound": 0}
    
    @classmethod
    def normalize_phone_number(cls, phone_number: str) -> str:
        """
        Normalize phone number to include country code
        
        Args:
            phone_number: Raw phone number
            
        Returns:
            Normalized phone number with country code
        """
        # Remove any non-digit characters
        cleaned = ''.join(filter(str.isdigit, phone_number))
        
        # If no country code, assume India (+91)
        if not cleaned.startswith('91') and len(cleaned) == 10:
            cleaned = '91' + cleaned
        
        # Add + prefix
        if not phone_number.startswith('+'):
            return '+' + cleaned
        
        return '+' + cleaned