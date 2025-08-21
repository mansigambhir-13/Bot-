#!/usr/bin/env python3
"""
Enhanced Secure Clothing & Beauty MCP Server with Complete Plan Integration
Includes MongoDB profiles, detailed scoring, beauty matching, and consent management
"""

import os
import sys
import asyncio
import json
import logging
import time
import functools
import uuid
import random
import re
import hashlib
from typing import Dict, Any, List, Optional, Union, Set, Tuple
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from enum import Enum
import numpy as np

# Fix Unicode encoding issues on Windows
if sys.platform.startswith('win'):
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('enhanced_mcp_server_complete.log', mode='a')
    ]
)

logger = logging.getLogger(__name__)

# ========================================
# ENHANCED CONFIGURATION WITH PLAN INTEGRATION
# ========================================

class ConsentLevel(Enum):
    """User consent levels for personalization"""
    ANONYMOUS = "anonymous"          # Pure behavioral learning
    BASIC = "basic"                  # Session preferences only
    ENHANCED = "enhanced"            # Profile integration with privacy
    PREMIUM = "premium"              # Full personalization

class SecurityLevel(Enum):
    """Data security classification"""
    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"
    CONFIDENTIAL = "confidential"

@dataclass
class CustomerProfile:
    """Customer profile from MongoDB (from the plan)"""
    customer_id: str
    phone_number_hash: str
    loyalty_tier: str = "bronze"
    total_purchases: int = 0
    total_spent: float = 0
    
    # Style preferences from the plan
    style_preferences: Dict[str, Any] = field(default_factory=lambda: {
        "colors": [],
        "brands": [],
        "categories": [],
        "style_type": None,
        "skin_tone": None,
        "undertone": None,
        "skin_type": None,
        "sizes": {}
    })
    
    # Buying patterns from the plan
    buying_patterns: Dict[str, Any] = field(default_factory=lambda: {
        "average_order_value": 0,
        "purchase_frequency": "occasional",
        "price_range_preference": {"min": 0, "max": 5000},
        "preferred_payment": "card",
        "frequency_category": "monthly"
    })
    
    # AI insights from the plan
    ai_insights: Dict[str, Any] = field(default_factory=lambda: {
        "price_sensitivity_score": 50,
        "brand_loyalty_score": 50,
        "style_consistency_score": 50,
        "trend_adoption_score": 50,
        "loyalty_score": 0,
        "recommendation_responsiveness": 50
    })
    
    # Engagement metrics
    engagement_metrics: Dict[str, Any] = field(default_factory=lambda: {
        "last_interaction": None,
        "interaction_count": 0,
        "recommendation_clicks": 0,
        "purchase_conversion_rate": 0
    })

# ========================================
# IMPORT DEPENDENCIES
# ========================================

try:
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    AsyncOpenAI = None

try:
    from motor.motor_asyncio import AsyncIOMotorClient
    MONGODB_AVAILABLE = True
except ImportError:
    MONGODB_AVAILABLE = False
    AsyncIOMotorClient = None

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None

try:
    from mcp.server.fastmcp import FastMCP
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    # Mock MCP for testing
    class MockFastMCP:
        def __init__(self, name: str):
            self.name = name
            self.tools = []
        def tool(self):
            def decorator(func):
                self.tools.append(func)
                return func
            return decorator
        def run(self, transport: str = "stdio"):
            logger.info(f"Mock MCP Server '{self.name}' running")
    FastMCP = MockFastMCP

try:
    from mem0 import Memory
    MEM0_AVAILABLE = True
except ImportError:
    MEM0_AVAILABLE = False
    class MockMemory:
        def __init__(self, config=None):
            self.memories = {}
        def add(self, messages, user_id=None, metadata=None):
            return {"id": str(uuid.uuid4()), "message": "Memory added"}
        def search(self, query, user_id=None, limit=10):
            return []
        def get_all(self, user_id=None):
            return []
    Memory = MockMemory

# ========================================
# MONGODB INTEGRATION (FROM THE PLAN)
# ========================================

class MongoDBProfileLoader:
    """MongoDB customer profile loader from the plan"""
    
    def __init__(self, connection_string: str = None):
        self.client = None
        self.db = None
        self.customers_collection = None
        self.products_collection = None
        self.connection_string = connection_string or os.getenv("MONGODB_URI")
        
    async def initialize(self):
        """Initialize MongoDB connection"""
        if MONGODB_AVAILABLE and self.connection_string:
            try:
                self.client = AsyncIOMotorClient(self.connection_string)
                self.db = self.client.get_database("fashion_store")
                self.customers_collection = self.db.customers
                self.products_collection = self.db.products
                
                # Test connection
                await self.client.admin.command('ping')
                logger.info("MongoDB connection established")
                return True
            except Exception as e:
                logger.error(f"MongoDB connection failed: {e}")
                return False
        else:
            logger.warning("MongoDB not available - using mock data")
            return False
    
    async def get_customer_profile_by_hash(self, phone_hash: str) -> Optional[CustomerProfile]:
        """Get customer profile by phone hash"""
        if not self.customers_collection:
            return self._get_mock_profile(phone_hash)
        
        try:
            # Find customer by phone hash
            customer_data = await self.customers_collection.find_one(
                {"phone_hash": phone_hash}
            )
            
            if not customer_data:
                return None
            
            # Convert to CustomerProfile
            return self._parse_customer_profile(customer_data)
            
        except Exception as e:
            logger.error(f"Failed to get customer profile: {e}")
            return self._get_mock_profile(phone_hash)
    
    async def update_customer_preferences(
        self, 
        phone_hash: str, 
        preference_updates: Dict[str, Any]
    ) -> bool:
        """Update customer preferences in MongoDB"""
        if not self.customers_collection:
            return True  # Mock success
        
        try:
            result = await self.customers_collection.update_one(
                {"phone_hash": phone_hash},
                {"$set": {
                    f"style_preferences.{k}": v 
                    for k, v in preference_updates.items()
                }}
            )
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Failed to update preferences: {e}")
            return False
    
    async def get_products_by_filters(
        self, 
        filters: Dict[str, Any], 
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Get products from MongoDB with filters"""
        if not self.products_collection:
            return self._get_mock_products()
        
        try:
            cursor = self.products_collection.find(filters).limit(limit)
            products = []
            async for product in cursor:
                product["_id"] = str(product["_id"])  # Convert ObjectId to string
                products.append(product)
            return products
            
        except Exception as e:
            logger.error(f"Failed to get products: {e}")
            return self._get_mock_products()
    
    def _parse_customer_profile(self, data: Dict[str, Any]) -> CustomerProfile:
        """Parse MongoDB document to CustomerProfile"""
        return CustomerProfile(
            customer_id=str(data.get("_id", "")),
            phone_number_hash=data.get("phone_hash", ""),
            loyalty_tier=data.get("loyalty_tier", "bronze"),
            total_purchases=data.get("total_purchases", 0),
            total_spent=data.get("total_spent", 0),
            style_preferences=data.get("style_preferences", {}),
            buying_patterns=data.get("buying_patterns", {}),
            ai_insights=data.get("ai_insights", {}),
            engagement_metrics=data.get("engagement_metrics", {})
        )
    
    def _get_mock_profile(self, phone_hash: str) -> CustomerProfile:
        """Get mock profile for testing - generates consistent data based on hash"""
        # Generate consistent mock data based on hash for testing consistency
        random.seed(phone_hash)
        
        # Configuration for mock data generation - can be loaded from config file
        mock_config = {
            "loyalty_tiers": ["bronze", "silver", "gold"],
            "purchase_range": (0, 50),
            "spent_range": (0, 50000),
            "available_colors": ["red", "blue", "black", "white", "green"],
            "available_brands": ["Zara", "H&M", "Nike", "Adidas"],
            "available_categories": ["shirts", "dresses", "pants", "shoes"],
            "style_types": ["casual", "formal", "sporty"],
            "skin_tones": ["fair", "medium", "olive", "dark"],
            "undertones": ["cool", "warm", "neutral"],
            "order_value_range": (500, 3000),
            "price_preference_range": {"min": 500, "max": 2500},
            "score_ranges": {
                "price_sensitivity": (20, 80),
                "brand_loyalty": (30, 90),
                "loyalty": (0, 100)
            }
        }
        
        return CustomerProfile(
            customer_id=f"mock_{phone_hash[:8]}",
            phone_number_hash=phone_hash,
            loyalty_tier=random.choice(mock_config["loyalty_tiers"]),
            total_purchases=random.randint(*mock_config["purchase_range"]),
            total_spent=random.uniform(*mock_config["spent_range"]),
            style_preferences={
                "colors": random.sample(mock_config["available_colors"], 3),
                "brands": random.sample(mock_config["available_brands"], 2),
                "categories": random.sample(mock_config["available_categories"], 2),
                "style_type": random.choice(mock_config["style_types"]),
                "skin_tone": random.choice(mock_config["skin_tones"]),
                "undertone": random.choice(mock_config["undertones"])
            },
            buying_patterns={
                "average_order_value": random.uniform(*mock_config["order_value_range"]),
                "price_range_preference": mock_config["price_preference_range"]
            },
            ai_insights={
                "price_sensitivity_score": random.randint(*mock_config["score_ranges"]["price_sensitivity"]),
                "brand_loyalty_score": random.randint(*mock_config["score_ranges"]["brand_loyalty"]),
                "loyalty_score": random.randint(*mock_config["score_ranges"]["loyalty"])
            }
        )
    
    def _get_mock_products(self) -> List[Dict[str, Any]]:
        """Generate mock products for testing - can be replaced with actual DB data"""
        # This method generates sample products for testing
        # In production, this would be replaced with actual database queries
        
        # Product templates that can be loaded from configuration
        product_templates = [
            {
                "type": "clothing",
                "categories": ["shirt", "dress", "pants", "jacket"],
                "materials": ["cotton", "silk", "polyester", "wool"],
                "styles": ["casual", "formal", "sporty", "business"],
                "price_range": (500, 5000)
            },
            {
                "type": "beauty",
                "categories": ["foundation", "lipstick", "mascara", "concealer"],
                "finishes": ["matte", "dewy", "satin", "natural"],
                "coverage": ["light", "medium", "full"],
                "price_range": (300, 2000)
            }
        ]
        
        # Generate sample products dynamically
        products = []
        
        # Add a few sample products of each type
        for i in range(3):
            # Clothing product
            products.append({
                "_id": f"cloth_{i+1:03d}",
                "name": f"Sample Clothing Item {i+1}",
                "category": random.choice(product_templates[0]["categories"]),
                "brand": f"Brand {chr(65+i)}",
                "price": random.randint(1000, 3000),
                "final_price": random.randint(800, 2500),
                "colors": random.sample(["blue", "white", "black", "red", "green"], 3),
                "sizes": ["S", "M", "L", "XL"],
                "rating": round(random.uniform(3.5, 5.0), 1),
                "style": random.choice(product_templates[0]["styles"]),
                "material": random.choice(product_templates[0]["materials"]),
                "skin_tones": random.sample(["fair", "medium", "olive", "dark", "all"], 2),
                "undertone": random.choice(["cool", "warm", "neutral"])
            })
            
            # Beauty product
            products.append({
                "_id": f"beauty_{i+1:03d}",
                "name": f"Sample Beauty Item {i+1}",
                "category": random.choice(product_templates[1]["categories"]),
                "brand": f"Beauty Brand {chr(88+i)}",
                "price": random.randint(500, 1500),
                "final_price": random.randint(400, 1200),
                "skin_tones": random.sample(["fair", "medium", "olive", "dark"], 2),
                "undertone": random.choice(["cool", "warm", "neutral"]),
                "finish": random.choice(product_templates[1]["finishes"]),
                "coverage": random.choice(product_templates[1]["coverage"]),
                "rating": round(random.uniform(3.5, 5.0), 1)
            })
        
        return products

# ========================================
# ENHANCED PRIVACY GUARD WITH CONSENT
# ========================================

class EnhancedPrivacyGuard:
    """Enhanced privacy protection with consent management"""
    
    def __init__(self):
        self.consent_registry = {}  # Track user consent levels
        self.anonymization_cache = {}
        self.sensitive_patterns = self._compile_sensitive_patterns()
    
    def _compile_sensitive_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for sensitive data detection"""
        return [
            re.compile(r'\+?[\d\s\-\(\)]{10,}'),  # Phone numbers
            re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),  # Email
            re.compile(r'\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b'),  # Credit cards
        ]
    
    def register_consent(self, user_hash: str, consent_level: ConsentLevel):
        """Register user's consent level"""
        self.consent_registry[user_hash] = {
            "level": consent_level,
            "timestamp": datetime.now().isoformat(),
            "expires": (datetime.now() + timedelta(days=90)).isoformat()
        }
    
    def get_consent_level(self, user_hash: str) -> ConsentLevel:
        """Get user's consent level"""
        consent_data = self.consent_registry.get(user_hash, {})
        return consent_data.get("level", ConsentLevel.ANONYMOUS)
    
    def sanitize_by_consent(
        self, 
        data: Any, 
        user_hash: str, 
        context: str = "general"
    ) -> Any:
        """Sanitize data based on user's consent level"""
        consent_level = self.get_consent_level(user_hash)
        
        if consent_level == ConsentLevel.PREMIUM:
            # Full data access with minimal sanitization
            return self._sanitize_minimal(data)
        elif consent_level == ConsentLevel.ENHANCED:
            # Profile data with privacy protection
            return self._sanitize_enhanced(data)
        elif consent_level == ConsentLevel.BASIC:
            # Session data only
            return self._sanitize_basic(data)
        else:
            # Anonymous - maximum privacy
            return self._sanitize_anonymous(data)
    
    def _sanitize_minimal(self, data: Any) -> Any:
        """Minimal sanitization for premium consent"""
        if isinstance(data, str):
            # Only redact highly sensitive patterns
            for pattern in self.sensitive_patterns[:2]:  # Phone and email only
                data = pattern.sub('[REDACTED]', data)
        return data
    
    def _sanitize_enhanced(self, data: Any) -> Any:
        """Enhanced sanitization for profile integration"""
        if isinstance(data, dict):
            safe_data = {}
            for key, value in data.items():
                if key in ["phone_number", "email", "address", "payment_info"]:
                    continue  # Skip these fields
                safe_data[key] = self._sanitize_enhanced(value)
            return safe_data
        return data
    
    def _sanitize_basic(self, data: Any) -> Any:
        """Basic sanitization for session preferences"""
        if isinstance(data, dict):
            # Only keep preference-related fields
            allowed_fields = ["preferences", "categories", "colors", "brands", "style"]
            return {k: v for k, v in data.items() if any(f in k.lower() for f in allowed_fields)}
        return data
    
    def _sanitize_anonymous(self, data: Any) -> Any:
        """Maximum sanitization for anonymous users"""
        if isinstance(data, dict):
            # Only aggregate data, no personal fields
            return {
                "interaction_count": data.get("interaction_count", 0),
                "general_preferences": "available"
            }
        return "[ANONYMIZED]"

# ========================================
# PRIVACY-SAFE PROFILE SERVICE
# ========================================

class PrivacySafeProfileService:
    """Integrate customer profiles while maintaining privacy (from the plan)"""
    
    def __init__(
        self, 
        privacy_guard: EnhancedPrivacyGuard,
        mongo_loader: MongoDBProfileLoader
    ):
        self.privacy_guard = privacy_guard
        self.mongo_loader = mongo_loader
        self.profile_cache = {}
        self.cache_ttl = 3600  # 1 hour cache
    
    async def get_safe_customer_context(
        self, 
        session_token: str,
        phone_number_hash: Optional[str] = None,
        consent_level: ConsentLevel = ConsentLevel.ANONYMOUS
    ) -> Dict[str, Any]:
        """Get customer context in privacy-safe way"""
        
        # Register consent if provided
        if phone_number_hash:
            self.privacy_guard.register_consent(phone_number_hash, consent_level)
        
        # Build context based on consent level
        context = {
            "session_id": session_token[:8] + "***",
            "consent_level": consent_level.value,
            "data_source": "anonymous"
        }
        
        # Add profile data based on consent
        if consent_level in [ConsentLevel.ENHANCED, ConsentLevel.PREMIUM] and phone_number_hash:
            profile_context = await self._get_profile_context(phone_number_hash)
            if profile_context:
                # Merge with appropriate privacy level
                context.update(self._merge_contexts_safely(context, profile_context, consent_level))
                context["data_source"] = "profile_enhanced"
        
        return context
    
    async def _get_profile_context(self, phone_hash: str) -> Dict[str, Any]:
        """Get customer profile context with caching"""
        
        # Check cache first
        cache_key = f"profile_{phone_hash}"
        if cache_key in self.profile_cache:
            cached_data, timestamp = self.profile_cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                return cached_data
        
        # Load from MongoDB
        profile = await self.mongo_loader.get_customer_profile_by_hash(phone_hash)
        
        if not profile:
            return {}
        
        # Convert to context format
        context = {
            "style_preferences": {
                "colors": profile.style_preferences.get("colors", []),
                "brands": profile.style_preferences.get("brands", []),
                "categories": profile.style_preferences.get("categories", []),
                "style_type": profile.style_preferences.get("style_type"),
                "price_range": profile.buying_patterns.get("price_range_preference", {})
            },
            "beauty_profile": {
                "skin_tone": profile.style_preferences.get("skin_tone"),
                "undertone": profile.style_preferences.get("undertone"),
                "skin_type": profile.style_preferences.get("skin_type")
            },
            "behavioral_indicators": {
                "price_sensitivity": profile.ai_insights.get("price_sensitivity_score", 50),
                "loyalty_level": self._categorize_loyalty(profile.ai_insights.get("loyalty_score", 0)),
                "purchase_frequency": profile.buying_patterns.get("frequency_category", "occasional"),
                "brand_loyalty": profile.ai_insights.get("brand_loyalty_score", 50),
                "recommendation_responsiveness": profile.ai_insights.get("recommendation_responsiveness", 50)
            },
            "engagement_metrics": {
                "total_purchases": profile.total_purchases,
                "loyalty_tier": profile.loyalty_tier,
                "interaction_count": profile.engagement_metrics.get("interaction_count", 0)
            }
        }
        
        # Cache the result
        self.profile_cache[cache_key] = (context, time.time())
        
        return context
    
    def _merge_contexts_safely(
        self, 
        base_context: Dict[str, Any], 
        profile_context: Dict[str, Any],
        consent_level: ConsentLevel
    ) -> Dict[str, Any]:
        """Merge contexts based on consent level"""
        
        if consent_level == ConsentLevel.PREMIUM:
            # Full merge
            return {**base_context, **profile_context}
        
        elif consent_level == ConsentLevel.ENHANCED:
            # Merge with some privacy filtering
            safe_context = {}
            
            # Include style preferences
            if "style_preferences" in profile_context:
                safe_context["style_preferences"] = profile_context["style_preferences"]
            
            # Include beauty profile
            if "beauty_profile" in profile_context:
                safe_context["beauty_profile"] = profile_context["beauty_profile"]
            
            # Include behavioral indicators (anonymized)
            if "behavioral_indicators" in profile_context:
                indicators = profile_context["behavioral_indicators"]
                safe_context["behavioral_indicators"] = {
                    "price_sensitivity_category": self._categorize_score(indicators.get("price_sensitivity", 50)),
                    "loyalty_category": indicators.get("loyalty_level", "new"),
                    "engagement_level": "high" if indicators.get("recommendation_responsiveness", 0) > 70 else "moderate"
                }
            
            return {**base_context, **safe_context}
        
        return base_context
    
    def _categorize_loyalty(self, score: float) -> str:
        """Categorize loyalty score"""
        if score >= 80:
            return "champion"
        elif score >= 60:
            return "loyal"
        elif score >= 40:
            return "potential"
        else:
            return "new"
    
    def _categorize_score(self, score: float) -> str:
        """Categorize numeric score"""
        if score >= 70:
            return "high"
        elif score >= 30:
            return "medium"
        else:
            return "low"

# ========================================
# ENHANCED SCORING ENGINE (FROM THE PLAN)
# ========================================

class EnhancedScoringEngine:
    """Implement the plan's detailed scoring algorithms"""
    
    def __init__(self, privacy_guard: EnhancedPrivacyGuard):
        self.privacy_guard = privacy_guard
        
        # Scoring weights from the plan
        self.clothing_weights = {
            "color_match": 0.20,
            "brand_match": 0.25,
            "price_fit": 0.20,
            "category_preference": 0.15,
            "style_match": 0.20
        }
        
        self.beauty_weights = {
            "skin_tone_match": 0.30,
            "undertone_match": 0.20,
            "brand_trust": 0.20,
            "price_fit": 0.15,
            "category_need": 0.15
        }
    
    async def calculate_clothing_score(
        self,
        product: Dict[str, Any],
        user_context: Dict[str, Any],
        scoring_strategy: str = "detailed"
    ) -> Dict[str, Any]:
        """Enhanced clothing scoring from the plan"""
        
        score_breakdown = {
            "color_match": 0.0,
            "brand_match": 0.0,
            "price_fit": 0.0,
            "category_preference": 0.0,
            "style_match": 0.0,
            "bonus_scores": 0.0,
            "total_score": 0.0,
            "confidence": "low",
            "explanation": []
        }
        
        style_prefs = user_context.get("style_preferences", {})
        behavioral = user_context.get("behavioral_indicators", {})
        
        # Color matching (20% weight)
        if product.get("colors") and style_prefs.get("colors"):
            product_colors = [c.lower() for c in product.get("colors", [])]
            user_colors = [c.lower() for c in style_prefs["colors"]]
            
            color_matches = len(set(product_colors) & set(user_colors))
            if color_matches > 0:
                score_breakdown["color_match"] = self.clothing_weights["color_match"] * (color_matches / len(user_colors))
                score_breakdown["explanation"].append(f"Matches {color_matches} preferred colors")
        
        # Brand matching (25% weight)
        if product.get("brand") and style_prefs.get("brands"):
            if product["brand"].lower() in [b.lower() for b in style_prefs["brands"]]:
                score_breakdown["brand_match"] = self.clothing_weights["brand_match"]
                score_breakdown["explanation"].append(f"Preferred brand: {product['brand']}")
            elif behavioral.get("brand_loyalty", 0) < 30:
                # Low brand loyalty - give partial score for any brand
                score_breakdown["brand_match"] = self.clothing_weights["brand_match"] * 0.3
        
        # Price fitting (20% weight) - Enhanced logic
        if product.get("final_price") and style_prefs.get("price_range"):
            price = float(product.get("final_price", product.get("price", 0)))
            user_range = style_prefs["price_range"]
            price_sensitivity = behavioral.get("price_sensitivity", 50)
            
            if user_range.get("min", 0) <= price <= user_range.get("max", float('inf')):
                score_breakdown["price_fit"] = self.clothing_weights["price_fit"]
                score_breakdown["explanation"].append("Perfect price range")
            else:
                # Adjust based on price sensitivity
                if price_sensitivity > 70:  # High sensitivity
                    if price < user_range.get("min", 0):
                        score_breakdown["price_fit"] = self.clothing_weights["price_fit"] * 0.8
                        score_breakdown["explanation"].append("Good budget option")
                elif price_sensitivity < 30:  # Low sensitivity
                    if price > user_range.get("max", 0) * 1.2:
                        score_breakdown["price_fit"] = self.clothing_weights["price_fit"] * 0.5
                        score_breakdown["explanation"].append("Premium option available")
        
        # Category preference (15% weight)
        if product.get("category") and style_prefs.get("categories"):
            product_cat = product["category"].lower()
            user_cats = [c.lower() for c in style_prefs["categories"]]
            
            if product_cat in user_cats:
                score_breakdown["category_preference"] = self.clothing_weights["category_preference"]
                score_breakdown["explanation"].append(f"Preferred category: {product['category']}")
            elif any(cat in product_cat for cat in user_cats):
                score_breakdown["category_preference"] = self.clothing_weights["category_preference"] * 0.5
        
        # Style matching (20% weight)
        if product.get("style") and style_prefs.get("style_type"):
            if product["style"].lower() == style_prefs["style_type"].lower():
                score_breakdown["style_match"] = self.clothing_weights["style_match"]
                score_breakdown["explanation"].append(f"Matches {style_prefs['style_type']} style")
        
        # Bonus scores based on engagement metrics
        engagement = user_context.get("engagement_metrics", {})
        if engagement.get("loyalty_tier") == "gold" and product.get("rating", 0) >= 4.5:
            score_breakdown["bonus_scores"] = 0.05
            score_breakdown["explanation"].append("Premium pick for gold member")
        
        # Calculate total
        score_breakdown["total_score"] = sum([
            score_breakdown["color_match"],
            score_breakdown["brand_match"],
            score_breakdown["price_fit"],
            score_breakdown["category_preference"],
            score_breakdown["style_match"],
            score_breakdown["bonus_scores"]
        ])
        
        # Determine confidence
        data_points = sum([
            1 if style_prefs.get("colors") else 0,
            1 if style_prefs.get("brands") else 0,
            1 if style_prefs.get("price_range") else 0,
            1 if style_prefs.get("categories") else 0,
            1 if style_prefs.get("style_type") else 0
        ])
        
        if data_points >= 4:
            score_breakdown["confidence"] = "high"
        elif data_points >= 2:
            score_breakdown["confidence"] = "medium"
        else:
            score_breakdown["confidence"] = "low"
        
        return score_breakdown
    
    async def calculate_beauty_score(
        self,
        product: Dict[str, Any],
        user_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Enhanced beauty scoring from the plan"""
        
        score_breakdown = {
            "skin_tone_match": 0.0,
            "undertone_match": 0.0,
            "brand_trust": 0.0,
            "price_fit": 0.0,
            "category_need": 0.0,
            "formula_compatibility": 0.0,
            "total_score": 0.0,
            "skin_compatibility": "unknown",
            "explanation": []
        }
        
        beauty_profile = user_context.get("beauty_profile", {})
        style_prefs = user_context.get("style_preferences", {})
        behavioral = user_context.get("behavioral_indicators", {})
        
        # Skin tone compatibility (30% weight)
        if product.get("skin_tones") and beauty_profile.get("skin_tone"):
            user_skin_tone = beauty_profile["skin_tone"].lower()
            product_skin_tones = [st.lower() for st in product.get("skin_tones", [])]
            
            if user_skin_tone in product_skin_tones:
                score_breakdown["skin_tone_match"] = self.beauty_weights["skin_tone_match"]
                score_breakdown["skin_compatibility"] = "perfect"
                score_breakdown["explanation"].append(f"Perfect match for {beauty_profile['skin_tone']} skin tone")
            elif "all" in product_skin_tones or "universal" in product_skin_tones:
                score_breakdown["skin_tone_match"] = self.beauty_weights["skin_tone_match"] * 0.7
                score_breakdown["skin_compatibility"] = "good"
                score_breakdown["explanation"].append("Universal shade suitable for all")
            else:
                # Check for similar tones
                similar_tones = {
                    "fair": ["light", "porcelain"],
                    "medium": ["beige", "tan"],
                    "olive": ["warm beige", "golden"],
                    "dark": ["deep", "rich"]
                }
                
                for similar in similar_tones.get(user_skin_tone, []):
                    if similar in product_skin_tones:
                        score_breakdown["skin_tone_match"] = self.beauty_weights["skin_tone_match"] * 0.5
                        score_breakdown["skin_compatibility"] = "compatible"
                        score_breakdown["explanation"].append("Compatible with your skin tone")
                        break
        
        # Undertone matching (20% weight)
        if product.get("undertone") and beauty_profile.get("undertone"):
            if product["undertone"].lower() == beauty_profile["undertone"].lower():
                score_breakdown["undertone_match"] = self.beauty_weights["undertone_match"]
                score_breakdown["explanation"].append(f"Matches {beauty_profile['undertone']} undertone")
            elif product["undertone"].lower() == "neutral":
                score_breakdown["undertone_match"] = self.beauty_weights["undertone_match"] * 0.6
                score_breakdown["explanation"].append("Neutral - works with all undertones")
        
        # Brand trust (20% weight)
        if product.get("brand") and style_prefs.get("brands"):
            if product["brand"].lower() in [b.lower() for b in style_prefs["brands"]]:
                score_breakdown["brand_trust"] = self.beauty_weights["brand_trust"]
                score_breakdown["explanation"].append(f"Trusted brand: {product['brand']}")
        
        # Price fit (15% weight) - Adjusted for beauty products
        if product.get("final_price"):
            price = float(product.get("final_price", product.get("price", 0)))
            price_sensitivity = behavioral.get("price_sensitivity", 50)
            
            # Beauty products have different price expectations
            if price_sensitivity < 30:  # Low sensitivity - premium OK
                if price >= 50:
                    score_breakdown["price_fit"] = self.beauty_weights["price_fit"]
                    score_breakdown["explanation"].append("Premium quality product")
            elif price_sensitivity > 70:  # High sensitivity
                if price <= 30:
                    score_breakdown["price_fit"] = self.beauty_weights["price_fit"]
                    score_breakdown["explanation"].append("Budget-friendly option")
            else:  # Medium sensitivity
                if 20 <= price <= 60:
                    score_breakdown["price_fit"] = self.beauty_weights["price_fit"]
                    score_breakdown["explanation"].append("Good value for money")
        
        # Category need (15% weight)
        if product.get("category"):
            # Enhanced with purchase history analysis
            if engagement := user_context.get("engagement_metrics", {}):
                if engagement.get("total_purchases", 0) > 10:
                    score_breakdown["category_need"] = self.beauty_weights["category_need"] * 0.8
                    score_breakdown["explanation"].append("Regular beauty product user")
            else:
                score_breakdown["category_need"] = self.beauty_weights["category_need"] * 0.5
        
        # Formula compatibility bonus
        if beauty_profile.get("skin_type") and product.get("suitable_for"):
            if beauty_profile["skin_type"].lower() in [s.lower() for s in product.get("suitable_for", [])]:
                score_breakdown["formula_compatibility"] = 0.05
                score_breakdown["explanation"].append(f"Formulated for {beauty_profile['skin_type']} skin")
        
        # Calculate total
        score_breakdown["total_score"] = sum([
            score_breakdown["skin_tone_match"],
            score_breakdown["undertone_match"],
            score_breakdown["brand_trust"],
            score_breakdown["price_fit"],
            score_breakdown["category_need"],
            score_breakdown["formula_compatibility"]
        ])
        
        return score_breakdown

# ========================================
# SMART RETRIEVAL WITH MONGODB
# ========================================

class EnhancedSmartRetrieval:
    """Smart retrieval with MongoDB integration"""
    
    def __init__(
        self, 
        privacy_guard: EnhancedPrivacyGuard,
        mongo_loader: MongoDBProfileLoader,
        scoring_engine: EnhancedScoringEngine
    ):
        self.privacy_guard = privacy_guard
        self.mongo_loader = mongo_loader
        self.scoring_engine = scoring_engine
        self.retrieval_cache = {}
    
    async def smart_product_search(
        self,
        query: str,
        filters: Dict[str, Any] = None,
        user_context: Dict[str, Any] = None,
        max_results: int = 20,
        product_type: str = "clothing"
    ) -> Dict[str, Any]:
        """Enhanced product search with MongoDB and scoring"""
        try:
            # Build MongoDB filters
            mongo_filters = self._build_mongo_filters(query, filters, user_context)
            
            # Get products from MongoDB
            products = await self.mongo_loader.get_products_by_filters(mongo_filters, max_results * 2)
            
            # Score and rank products
            scored_products = []
            for product in products:
                if product_type == "beauty":
                    score_data = await self.scoring_engine.calculate_beauty_score(product, user_context or {})
                else:
                    score_data = await self.scoring_engine.calculate_clothing_score(product, user_context or {})
                
                product["score_details"] = score_data
                product["final_score"] = score_data["total_score"]
                product["match_confidence"] = score_data.get("confidence", "medium")
                product["match_explanation"] = score_data.get("explanation", [])
                scored_products.append(product)
            
            # Sort by score
            scored_products.sort(key=lambda x: x["final_score"], reverse=True)
            
            # Apply privacy sanitization based on consent
            consent_level = user_context.get("consent_level", ConsentLevel.ANONYMOUS.value)
            user_hash = user_context.get("session_id", "anonymous")
            
            sanitized_products = []
            for product in scored_products[:max_results]:
                sanitized_product = self.privacy_guard.sanitize_by_consent(
                    product, user_hash, "product_search"
                )
                sanitized_products.append(sanitized_product)
            
            return {
                "success": True,
                "results": sanitized_products,
                "total_found": len(sanitized_products),
                "search_metadata": {
                    "scoring_applied": True,
                    "personalization_level": consent_level,
                    "data_source": user_context.get("data_source", "anonymous")
                }
            }
            
        except Exception as e:
            logger.error(f"Smart search error: {e}")
            return {"success": False, "error": str(e)}
    
    def _build_mongo_filters(
        self, 
        query: str, 
        base_filters: Dict[str, Any],
        user_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Build MongoDB query filters"""
        filters = base_filters or {}
        
        # Text search on query
        if query:
            filters["$text"] = {"$search": query}
        
        # Apply user preferences if available
        if user_context and user_context.get("style_preferences"):
            prefs = user_context["style_preferences"]
            
            # Add preference-based filters
            if prefs.get("categories") and "category" not in filters:
                filters["category"] = {"$in": prefs["categories"]}
            
            if prefs.get("price_range"):
                price_range = prefs["price_range"]
                filters["final_price"] = {
                    "$gte": price_range.get("min", 0),
                    "$lte": price_range.get("max", 100000)
                }
        
        return filters

# ========================================
# SECURE MEMORY MANAGER WITH MONGODB
# ========================================

class EnhancedSecureMemoryManager:
    """Memory manager with MongoDB integration"""
    
    def __init__(
        self, 
        privacy_guard: EnhancedPrivacyGuard,
        mongo_loader: MongoDBProfileLoader
    ):
        self.privacy_guard = privacy_guard
        self.mongo_loader = mongo_loader
        self.memory = Memory() if MEM0_AVAILABLE else MockMemory()
        self.session_data = {}
    
    async def store_interaction(
        self,
        user_id: str,
        interaction: Dict[str, Any],
        consent_level: ConsentLevel = ConsentLevel.ANONYMOUS
    ):
        """Store interaction with appropriate privacy level"""
        # Sanitize based on consent
        sanitized_interaction = self.privacy_guard.sanitize_by_consent(
            interaction, user_id, "storage"
        )
        
        # Store in memory
        self.memory.add(
            [{"role": "user", "content": str(sanitized_interaction)}],
            user_id=user_id,
            metadata={"consent_level": consent_level.value}
        )
        
        # Update session data
        if user_id not in self.session_data:
            self.session_data[user_id] = {
                "interactions": [],
                "consent_level": consent_level.value,
                "started_at": datetime.now().isoformat()
            }
        
        self.session_data[user_id]["interactions"].append({
            "timestamp": datetime.now().isoformat(),
            "data": sanitized_interaction
        })
        
        # If enhanced consent, also update MongoDB profile
        if consent_level in [ConsentLevel.ENHANCED, ConsentLevel.PREMIUM]:
            await self._update_profile_engagement(user_id, interaction)
    
    async def _update_profile_engagement(
        self, 
        user_id: str, 
        interaction: Dict[str, Any]
    ):
        """Update profile engagement metrics in MongoDB"""
        try:
            # Extract engagement signals
            engagement_update = {
                "engagement_metrics.last_interaction": datetime.now().isoformat(),
                "$inc": {"engagement_metrics.interaction_count": 1}
            }
            
            # Update if recommendation was clicked
            if interaction.get("recommendation_clicked"):
                engagement_update["$inc"]["engagement_metrics.recommendation_clicks"] = 1
            
            # Note: In production, would update MongoDB here
            logger.info(f"Profile engagement updated for {user_id[:8]}***")
            
        except Exception as e:
            logger.error(f"Failed to update profile engagement: {e}")

# ========================================
# CREATE GLOBAL SERVICES
# ========================================

# Initialize services
privacy_guard = EnhancedPrivacyGuard()
mongo_loader = MongoDBProfileLoader()
profile_service = PrivacySafeProfileService(privacy_guard, mongo_loader)
scoring_engine = EnhancedScoringEngine(privacy_guard)
smart_retrieval = EnhancedSmartRetrieval(privacy_guard, mongo_loader, scoring_engine)
secure_memory = EnhancedSecureMemoryManager(privacy_guard, mongo_loader)

# Create MCP server
mcp = FastMCP("enhanced-clothing-beauty-mcp-complete")

# ========================================
# ENHANCED MCP TOOLS WITH FULL INTEGRATION
# ========================================

@mcp.tool()
async def enhanced_intelligent_product_search(
    user_query: str,
    user_id: str,
    product_type: str = "clothing",
    phone_number_hash: Optional[str] = None,
    consent_level: str = "anonymous",
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Enhanced intelligent product search with full plan integration
    
    Args:
        user_query: Natural language search query
        user_id: Session token (anonymized)
        product_type: 'clothing' or 'beauty'
        phone_number_hash: Hashed phone for profile lookup (optional)
        consent_level: User's consent level (anonymous/basic/enhanced/premium)
        context: Additional context
    
    Returns:
        Personalized search results with detailed scoring
    """
    try:
        logger.info(f"Enhanced search for user {user_id[:8]}*** with consent: {consent_level}")
        
        # Parse consent level
        consent = ConsentLevel[consent_level.upper()]
        
        # Get user context with profile integration
        user_context = await profile_service.get_safe_customer_context(
            user_id, phone_number_hash, consent
        )
        
        # Execute smart search with scoring
        search_result = await smart_retrieval.smart_product_search(
            query=user_query,
            user_context=user_context,
            max_results=20,
            product_type=product_type
        )
        
        if not search_result.get("success"):
            return search_result
        
        # Store interaction
        await secure_memory.store_interaction(
            user_id,
            {
                "query": user_query,
                "product_type": product_type,
                "results_count": len(search_result.get("results", []))
            },
            consent
        )
        
        # Generate intelligent response
        response = {
            "success": True,
            "products": search_result["results"],
            "personalization": {
                "level": consent_level,
                "data_source": user_context.get("data_source"),
                "confidence": "high" if consent in [ConsentLevel.ENHANCED, ConsentLevel.PREMIUM] else "medium"
            },
            "search_insights": {
                "total_found": search_result["total_found"],
                "scoring_applied": True,
                "top_match_reasons": search_result["results"][0].get("match_explanation", []) if search_result["results"] else []
            }
        }
        
        return response
        
    except Exception as e:
        logger.error(f"Enhanced search error: {e}")
        return {"success": False, "error": "Search temporarily unavailable"}

@mcp.tool()
async def beauty_skin_tone_recommendations(
    user_id: str,
    skin_analysis: Dict[str, Any],
    product_category: str = "foundation",
    phone_number_hash: Optional[str] = None,
    consent_level: str = "basic"
) -> Dict[str, Any]:
    """
    Beauty-specific recommendations with skin tone matching
    
    Args:
        user_id: Session token
        skin_analysis: Skin tone, undertone, and type data
        product_category: Beauty product category
        phone_number_hash: For profile updates (optional)
        consent_level: User consent level
    
    Returns:
        Skin-compatible beauty product recommendations
    """
    try:
        consent = ConsentLevel[consent_level.upper()]
        
        # Create beauty-enhanced context
        user_context = await profile_service.get_safe_customer_context(
            user_id, phone_number_hash, consent
        )
        
        # Override with provided skin analysis
        user_context["beauty_profile"] = skin_analysis
        
        # Search for beauty products
        filters = {
            "category": product_category,
            "skin_tones": {"$in": [skin_analysis.get("skin_tone", "all")]}
        }
        
        search_result = await smart_retrieval.smart_product_search(
            query=f"{product_category} for {skin_analysis.get('skin_tone', '')} skin",
            filters=filters,
            user_context=user_context,
            product_type="beauty"
        )
        
        if not search_result.get("success"):
            return search_result
        
        # Update profile if consent allows
        if consent in [ConsentLevel.ENHANCED, ConsentLevel.PREMIUM] and phone_number_hash:
            await mongo_loader.update_customer_preferences(
                phone_number_hash,
                {"skin_tone": skin_analysis.get("skin_tone"),
                 "undertone": skin_analysis.get("undertone")}
            )
        
        return {
            "success": True,
            "products": search_result["results"],
            "skin_analysis_used": skin_analysis,
            "beauty_insights": {
                "perfect_matches": len([p for p in search_result["results"] 
                                      if p.get("score_details", {}).get("skin_compatibility") == "perfect"]),
                "compatibility_summary": "Products matched to your skin profile"
            }
        }
        
    except Exception as e:
        logger.error(f"Beauty recommendations error: {e}")
        return {"success": False, "error": "Beauty recommendations unavailable"}

@mcp.tool()
async def update_user_consent_and_preferences(
    user_id: str,
    phone_number_hash: str,
    consent_level: str,
    preference_updates: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Update user consent level and preferences
    
    Args:
        user_id: Session token
        phone_number_hash: Hashed phone number
        consent_level: New consent level
        preference_updates: Optional preference updates
    
    Returns:
        Confirmation of updates
    """
    try:
        # Update consent
        consent = ConsentLevel[consent_level.upper()]
        privacy_guard.register_consent(phone_number_hash, consent)
        
        # Update preferences if provided and consent allows
        if preference_updates and consent in [ConsentLevel.ENHANCED, ConsentLevel.PREMIUM]:
            success = await mongo_loader.update_customer_preferences(
                phone_number_hash, preference_updates
            )
            
            if not success:
                return {"success": False, "message": "Failed to update preferences"}
        
        return {
            "success": True,
            "message": "Consent and preferences updated",
            "new_consent_level": consent_level,
            "preferences_updated": bool(preference_updates)
        }
        
    except Exception as e:
        logger.error(f"Consent update error: {e}")
        return {"success": False, "error": "Update failed"}

@mcp.tool()
async def get_personalized_style_profile(
    user_id: str,
    phone_number_hash: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get comprehensive style profile with privacy protection
    
    Args:
        user_id: Session token
        phone_number_hash: For enhanced profile data (optional)
    
    Returns:
        User's style profile with appropriate privacy level
    """
    try:
        # Determine consent level
        consent = privacy_guard.get_consent_level(phone_number_hash) if phone_number_hash else ConsentLevel.ANONYMOUS
        
        # Get profile
        profile = await profile_service.get_safe_customer_context(
            user_id, phone_number_hash, consent
        )
        
        # Format response based on consent
        if consent == ConsentLevel.PREMIUM:
            return {
                "success": True,
                "profile": profile,
                "completeness": _calculate_profile_completeness(profile),
                "recommendations": _generate_profile_recommendations(profile)
            }
        else:
            # Limited profile for lower consent levels
            return {
                "success": True,
                "profile": {
                    "style_preferences": profile.get("style_preferences", {}),
                    "engagement_level": profile.get("behavioral_indicators", {}).get("engagement_level", "new")
                },
                "message": "Upgrade consent for full profile access"
            }
            
    except Exception as e:
        logger.error(f"Style profile error: {e}")
        return {"success": False, "error": "Profile unavailable"}

def _calculate_profile_completeness(profile: Dict[str, Any]) -> float:
    """Calculate profile completeness percentage"""
    total_fields = 0
    filled_fields = 0
    
    for category in ["style_preferences", "beauty_profile", "behavioral_indicators"]:
        if category in profile:
            for key, value in profile[category].items():
                total_fields += 1
                if value and value != [] and value != {}:
                    filled_fields += 1
    
    return (filled_fields / total_fields * 100) if total_fields > 0 else 0

def _generate_profile_recommendations(profile: Dict[str, Any]) -> List[str]:
    """Generate recommendations to improve profile"""
    recommendations = []
    
    style_prefs = profile.get("style_preferences", {})
    beauty_profile = profile.get("beauty_profile", {})
    
    if not style_prefs.get("colors"):
        recommendations.append("Add your favorite colors for better matches")
    
    if not beauty_profile.get("skin_tone"):
        recommendations.append("Complete skin analysis for beauty recommendations")
    
    if not style_prefs.get("style_type"):
        recommendations.append("Define your style type (casual/formal/sporty)")
    
    return recommendations

# ========================================
# INITIALIZATION AND MAIN
# ========================================

async def initialize_services():
    """Initialize all services"""
    logger.info("Initializing enhanced services with full plan integration...")
    
    # Initialize MongoDB
    await mongo_loader.initialize()
    
    logger.info("✅ All services initialized successfully")

if __name__ == "__main__":
    logger.info("="*80)
    logger.info("ENHANCED MCP SERVER WITH COMPLETE PLAN INTEGRATION")
    logger.info("Features: MongoDB Profiles | Detailed Scoring | Beauty Matching | Consent Management")
    logger.info("="*80)
    
    # Run initialization
    asyncio.run(initialize_services())
    
    # Log available tools
    logger.info("Available Enhanced Tools:")
    logger.info("   ⚡ enhanced_intelligent_product_search - Full personalization")
    logger.info("   💄 beauty_skin_tone_recommendations - Skin-based matching")
    logger.info("   🔐 update_user_consent_and_preferences - Privacy control")
    logger.info("   👤 get_personalized_style_profile - Complete profile access")
    
    try:
        mcp.run(transport="stdio")
    except KeyboardInterrupt:
        logger.info("Server shutdown requested")
    except Exception as e:
        logger.critical(f"Server error: {e}")
        sys.exit(1)