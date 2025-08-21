"""
Customer Profile Model for MongoDB
Stores enriched customer data from Mem0 for analytics and personalization
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from beanie import Document
from pydantic import Field, field_serializer
from pymongo import ASCENDING, DESCENDING
class CustomerProfile(Document):
    """
    Extended customer profile with personalized insights from Mem0
    """
    # User reference - now just store phone_number since User model is in Core_db
    phone_number: str = Field(..., json_schema_extra={"unique": True})  # Primary identifier
    
    # Style Preferences
    style_preferences: Dict[str, Any] = Field(default_factory=lambda: {
        "preferred_colors": [],
        "favorite_brands": [],
        "preferred_sizes": {},
        "style_types": [],  # casual, formal, ethnic, etc.
        "fabric_preferences": [],
        "occasion_preferences": []
    })
    
    # Buying Patterns
    buying_patterns: Dict[str, Any] = Field(default_factory=lambda: {
        "average_order_value": 0.0,
        "preferred_price_range": {"min": 0, "max": 0},
        "purchase_frequency": None,  # weekly, monthly, etc.
        "seasonal_patterns": [],
        "preferred_categories": [],
        "budget_consciousness": None  # low, medium, high
    })
    
    # Customer Segments
    segments: List[str] = Field(default_factory=list)  # vip, frequent_buyer, etc.
    
    # Communication Preferences
    communication: Dict[str, Any] = Field(default_factory=lambda: {
        "preferred_language": "en",
        "message_frequency_preference": "medium",
        "preferred_communication_times": [],
        "opt_in_promotions": True,
        "last_interaction": None
    })
    
    # AI-Generated Insights
    ai_insights: Dict[str, Any] = Field(default_factory=lambda: {
        "personality_traits": [],
        "shopping_motivations": [],
        "brand_affinities": [],
        "price_sensitivity": None,
        "decision_making_style": None,
        "loyalty_score": 0.0,
        "churn_risk": "low",
        "lifetime_value_prediction": 0.0
    })
    
    # Interaction History Summary
    interaction_summary: Dict[str, Any] = Field(default_factory=lambda: {
        "total_conversations": 0,
        "total_images_shared": 0,
        "common_queries": [],
        "favorite_products": [],
        "wishlist_items": [],
        "abandoned_carts": []
    })
    
    # Try-On History
    tryon_history: Dict[str, Any] = Field(default_factory=lambda: {
        "total_tryons": 0,
        "favorite_tryon_items": [],
        "tryon_conversion_rate": 0.0
    })
    
    # Feedback and Reviews
    feedback: Dict[str, Any] = Field(default_factory=lambda: {
        "satisfaction_score": None,
        "nps_score": None,
        "product_reviews": [],
        "service_feedback": []
    })
    
    # Mem0 Sync Metadata
    mem0_sync: Dict[str, Any] = Field(default_factory=lambda: {
        "last_sync": None,
        "memories_count": 0,
        "last_memory_id": None,
        "sync_status": "pending"
    })
    
    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "customer_profiles"
        indexes = [
            "phone_number",
            "segments",
            [("updated_at", DESCENDING)],
            [("ai_insights.loyalty_score", DESCENDING)],
            [("buying_patterns.average_order_value", DESCENDING)]
        ]
    
    # Field serializer for datetime fields
    @field_serializer('created_at', 'updated_at')
    def serialize_datetime(self, dt: datetime, _info) -> str:
        if dt:
            return dt.isoformat()
        return None
    
    def update_timestamp(self):
        """Update the updated_at timestamp"""
        self.updated_at = datetime.now(timezone.utc)
    
    async def before_save(self, *args, **kwargs):
        """Update timestamp before saving"""
        self.update_timestamp()
        await super().before_save(*args, **kwargs)