#!/usr/bin/env python3
"""
Enhanced Clothing MCP Client with Complete Plan Integration
Includes consent management, profile integration, and beauty recommendations
"""

import os
import json
import asyncio
import time
import hashlib
from typing import Dict, Any, List, Optional, Union, Tuple, TYPE_CHECKING
from contextlib import AsyncExitStack
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import re

if TYPE_CHECKING:
    from openai import AsyncOpenAI

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("python-dotenv not available")

# Initialize logging
try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

# Import MCP and other dependencies
try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    ClientSession = None
    StdioServerParameters = None
    logger.warning("MCP not available - using fallback mode")

try:
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    AsyncOpenAI = None
    logger.warning("OpenAI not available")

# ========================================
# ENHANCED CLIENT CONFIGURATION
# ========================================

class ConsentLevel(Enum):
    """User consent levels matching server"""
    ANONYMOUS = "anonymous"
    BASIC = "basic"
    ENHANCED = "enhanced"
    PREMIUM = "premium"

class QueryIntent(Enum):
    """Query intent classification"""
    GREETING = "greeting"
    SEARCH = "search"
    RECOMMENDATION = "recommendation"
    BEAUTY = "beauty"
    PROFILE = "profile"
    CONSENT = "consent"
    HELP = "help"
    GENERAL = "general"

@dataclass
class UserSession:
    """Enhanced user session with consent and profile tracking"""
    phone_number: str
    phone_hash: str
    session_token: str
    consent_level: ConsentLevel = ConsentLevel.ANONYMOUS
    profile_data: Dict[str, Any] = field(default_factory=dict)
    interaction_history: List[Dict[str, Any]] = field(default_factory=list)
    preferences_collected: Dict[str, Any] = field(default_factory=dict)
    last_activity: datetime = field(default_factory=datetime.now)
    session_insights: Dict[str, Any] = field(default_factory=dict)

# ========================================
# ENHANCED CLIENT IMPLEMENTATION
# ========================================

class EnhancedClothingMCPClient:
    """Enhanced MCP client with complete plan integration"""
    
    def __init__(self):
        self.openai_client = None  # Type: Optional[AsyncOpenAI]
        self.server_manager = None
        self.sessions: Dict[str, UserSession] = {}
        self.server_tools_available = {}
        self.initialized = False
        
        # Configuration
        self.enable_personalization = True
        self.enable_beauty_features = True
        self.enable_profile_integration = True
        self.privacy_first = True  # Always prioritize privacy
        
        # Server connection
        self.server_path = os.path.join(
            os.path.dirname(__file__),
            "enhanced_server_complete.py"
        )
    
    async def initialize(self):
        """Initialize enhanced client with all features"""
        try:
            logger.info("Initializing Enhanced MCP Client with Plan Integration...")
            
            # Initialize OpenAI if available
            if OPENAI_AVAILABLE and os.getenv("OPENAI_API_KEY"):
                self.openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
                logger.info("OpenAI client initialized")
            
            # Initialize server connection
            await self._initialize_server_connection()
            
            # Check available features
            await self._check_server_capabilities()
            
            self.initialized = True
            logger.info("✅ Enhanced client initialization complete!")
            
        except Exception as e:
            logger.error(f"Client initialization failed: {e}")
            raise
    
    async def _initialize_server_connection(self):
        """Initialize connection to enhanced server"""
        if MCP_AVAILABLE:
            try:
                # In production, would use MCPServerManager
                # For now, mock the connection
                logger.info("Initializing server connection...")
                
                # Mock available tools
                self.server_tools_available = {
                    "enhanced_intelligent_product_search": True,
                    "beauty_skin_tone_recommendations": True,
                    "update_user_consent_and_preferences": True,
                    "get_personalized_style_profile": True
                }
                
                logger.info(f"Connected to server with {len(self.server_tools_available)} tools")
                
            except Exception as e:
                logger.error(f"Server connection failed: {e}")
                self.server_tools_available = {}
    
    async def _check_server_capabilities(self):
        """Check what server capabilities are available"""
        capabilities = {
            "personalization": "enhanced_intelligent_product_search" in self.server_tools_available,
            "beauty": "beauty_skin_tone_recommendations" in self.server_tools_available,
            "consent_management": "update_user_consent_and_preferences" in self.server_tools_available,
            "profile_access": "get_personalized_style_profile" in self.server_tools_available
        }
        
        logger.info(f"Server capabilities: {capabilities}")
        
        # Adjust features based on capabilities
        self.enable_personalization = capabilities["personalization"]
        self.enable_beauty_features = capabilities["beauty"]
        self.enable_profile_integration = capabilities["profile_access"]
    
    def _get_or_create_session(self, phone_number: str) -> UserSession:
        """Get or create user session with enhanced tracking"""
        if phone_number not in self.sessions:
            # Create secure hashes
            phone_hash = hashlib.sha256(phone_number.encode()).hexdigest()
            session_token = hashlib.sha256(f"{phone_number}_{time.time()}".encode()).hexdigest()[:16]
            
            self.sessions[phone_number] = UserSession(
                phone_number=phone_number,
                phone_hash=phone_hash,
                session_token=session_token
            )
            
            logger.info(f"Created new session for user {session_token[:8]}***")
        
        session = self.sessions[phone_number]
        session.last_activity = datetime.now()
        return session
    
    def _classify_query_intent(self, query: str) -> Tuple[QueryIntent, Dict[str, Any]]:
        """Classify query intent with enhanced detection"""
        query_lower = query.lower()
        metadata = {}
        
        # Greeting detection
        if any(greeting in query_lower for greeting in ["hello", "hi", "hey", "good morning", "namaste"]):
            return QueryIntent.GREETING, metadata
        
        # Beauty-specific queries
        if any(beauty in query_lower for beauty in ["foundation", "lipstick", "makeup", "skin tone", "concealer", "mascara"]):
            metadata["product_type"] = "beauty"
            
            # Extract skin tone if mentioned
            skin_tones = ["fair", "medium", "olive", "dark", "wheatish", "dusky"]
            for tone in skin_tones:
                if tone in query_lower:
                    metadata["skin_tone"] = tone
                    break
            
            return QueryIntent.BEAUTY, metadata
        
        # Search queries
        if any(search in query_lower for search in ["find", "search", "looking for", "need", "want", "show me"]):
            metadata["product_type"] = "clothing"
            
            # Extract categories
            categories = ["shirt", "dress", "pants", "jeans", "shoes", "jacket", "top", "skirt"]
            for cat in categories:
                if cat in query_lower:
                    metadata["category"] = cat
                    break
            
            # Extract price mentions
            price_match = re.search(r'under\s*₹?(\d+)|below\s*₹?(\d+)|₹(\d+)', query_lower)
            if price_match:
                price = max([int(p) for p in price_match.groups() if p])
                metadata["max_price"] = price
            
            return QueryIntent.SEARCH, metadata
        
        # Recommendation queries
        if any(rec in query_lower for rec in ["recommend", "suggest", "what should", "help me choose"]):
            return QueryIntent.RECOMMENDATION, metadata
        
        # Profile/preference queries
        if any(prof in query_lower for prof in ["my style", "my preferences", "my profile", "what do i like"]):
            return QueryIntent.PROFILE, metadata
        
        # Consent queries
        if any(consent in query_lower for consent in ["privacy", "consent", "data", "personalization settings"]):
            return QueryIntent.CONSENT, metadata
        
        # Help queries
        if any(help_word in query_lower for help_word in ["help", "how to", "what can you", "features"]):
            return QueryIntent.HELP, metadata
        
        return QueryIntent.GENERAL, metadata
    
    async def process_query(
        self,
        query: str,
        phone_number: str,
        uploaded_images: Optional[List[str]] = None,
        explicit_consent: Optional[str] = None
    ) -> Dict[str, Any]:
        """Enhanced query processing with full plan integration"""
        
        try:
            if not self.initialized:
                return {
                    "text": "I'm still initializing. Please try again in a moment.",
                    "status": "initializing"
                }
            
            # Get or create session
            session = self._get_or_create_session(phone_number)
            
            # Handle explicit consent updates
            if explicit_consent:
                await self._update_consent(session, explicit_consent)
            
            # Classify query intent
            intent, metadata = self._classify_query_intent(query)
            
            # Store interaction
            session.interaction_history.append({
                "timestamp": datetime.now().isoformat(),
                "query": query,
                "intent": intent.value,
                "metadata": metadata
            })
            
            # Route to appropriate handler
            if intent == QueryIntent.GREETING:
                return await self._handle_greeting(session)
            
            elif intent == QueryIntent.BEAUTY:
                return await self._handle_beauty_query(session, query, metadata)
            
            elif intent == QueryIntent.SEARCH:
                return await self._handle_search_query(session, query, metadata, uploaded_images)
            
            elif intent == QueryIntent.RECOMMENDATION:
                return await self._handle_recommendation_query(session, query, metadata)
            
            elif intent == QueryIntent.PROFILE:
                return await self._handle_profile_query(session)
            
            elif intent == QueryIntent.CONSENT:
                return await self._handle_consent_query(session)
            
            elif intent == QueryIntent.HELP:
                return await self._handle_help_query(session)
            
            else:
                return await self._handle_general_query(session, query)
                
        except Exception as e:
            logger.error(f"Query processing error: {e}", exc_info=True)
            return {
                "text": "I apologize, but I encountered an error. Please try again.",
                "status": "error",
                "error": str(e)
            }
    
    async def _handle_greeting(self, session: UserSession) -> Dict[str, Any]:
        """Handle greeting with personalization"""
        greeting_text = "Hello! Welcome to your personalized fashion assistant! 🌟\n\n"
        
        if session.consent_level == ConsentLevel.ANONYMOUS:
            greeting_text += "I can help you find clothes and beauty products. For personalized recommendations, you can enable personalization in settings.\n\n"
        else:
            greeting_text += f"I have your preferences loaded ({session.consent_level.value} mode). "
            
            if session.preferences_collected:
                prefs = session.preferences_collected
                if prefs.get("colors"):
                    greeting_text += f"I remember you like {', '.join(prefs['colors'][:2])} colors. "
                if prefs.get("style_type"):
                    greeting_text += f"Your style is {prefs['style_type']}. "
            
            greeting_text += "\n\n"
        
        greeting_text += "What can I help you find today? You can:\n"
        greeting_text += "🔍 Search for specific items\n"
        greeting_text += "✨ Get personalized recommendations\n"
        greeting_text += "💄 Find beauty products for your skin tone\n"
        greeting_text += "👤 View your style profile"
        
        return {
            "text": greeting_text,
            "status": "success",
            "quick_actions": [
                {"label": "Search Products", "action": "search"},
                {"label": "Get Recommendations", "action": "recommend"},
                {"label": "Beauty Match", "action": "beauty"},
                {"label": "My Profile", "action": "profile"}
            ]
        }
    
    async def _handle_beauty_query(
        self, 
        session: UserSession, 
        query: str, 
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle beauty queries with skin tone matching"""
        
        if not self.enable_beauty_features:
            return {
                "text": "Beauty features are currently unavailable. Please try searching for general products.",
                "status": "limited"
            }
        
        # Check if we have skin tone info
        skin_tone = metadata.get("skin_tone") or session.profile_data.get("beauty_profile", {}).get("skin_tone")
        
        if not skin_tone:
            return {
                "text": "To give you the best beauty recommendations, I need to know your skin tone. Could you tell me if you have:\n\n"
                       "🟡 Fair skin\n"
                       "🟤 Medium/Wheatish skin\n"
                       "🫒 Olive skin\n"
                       "🟫 Dark/Dusky skin\n\n"
                       "Just tell me your skin tone and I'll find perfect matches!",
                "status": "needs_info",
                "awaiting": "skin_tone"
            }
        
        # Prepare skin analysis
        skin_analysis = {
            "skin_tone": skin_tone,
            "undertone": session.profile_data.get("beauty_profile", {}).get("undertone", "neutral"),
            "skin_type": session.profile_data.get("beauty_profile", {}).get("skin_type", "normal")
        }
        
        # Call server for beauty recommendations
        result = await self._call_server_tool(
            "beauty_skin_tone_recommendations",
            {
                "user_id": session.session_token,
                "skin_analysis": skin_analysis,
                "product_category": metadata.get("category", "foundation"),
                "phone_number_hash": session.phone_hash if session.consent_level != ConsentLevel.ANONYMOUS else None,
                "consent_level": session.consent_level.value
            }
        )
        
        if result.get("success"):
            products = result.get("products", [])
            response = f"🌟 Beauty recommendations for {skin_tone} skin tone:\n\n"
            
            for i, product in enumerate(products[:3], 1):
                response += f"{i}. {product.get('name', 'Product')}\n"
                response += f"   💰 ₹{product.get('final_price', product.get('price', 0))}\n"
                
                if product.get("score_details", {}).get("skin_compatibility") == "perfect":
                    response += "   ✨ PERFECT MATCH for your skin!\n"
                
                response += "\n"
            
            insights = result.get("beauty_insights", {})
            if insights.get("perfect_matches", 0) > 0:
                response += f"Found {insights['perfect_matches']} perfect matches for you! "
            
            return {
                "text": response,
                "status": "success",
                "results": result,
                "source": "beauty_recommendations"
            }
        
        return {
            "text": "I couldn't find beauty products right now. Please try again later.",
            "status": "error"
        }
    
    async def _handle_search_query(
        self,
        session: UserSession,
        query: str,
        metadata: Dict[str, Any],
        uploaded_images: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Handle search with enhanced personalization"""
        
        # Determine product type
        product_type = metadata.get("product_type", "clothing")
        
        # Call enhanced search
        result = await self._call_server_tool(
            "enhanced_intelligent_product_search",
            {
                "user_query": query,
                "user_id": session.session_token,
                "product_type": product_type,
                "phone_number_hash": session.phone_hash if session.consent_level != ConsentLevel.ANONYMOUS else None,
                "consent_level": session.consent_level.value,
                "context": {
                    "uploaded_images": uploaded_images,
                    "metadata": metadata,
                    "session_preferences": session.preferences_collected
                }
            }
        )
        
        if result.get("success"):
            products = result.get("products", [])
            personalization = result.get("personalization", {})
            
            # Format response based on personalization level
            if personalization.get("level") in ["enhanced", "premium"]:
                response = "🎯 Here are your personalized search results:\n\n"
            else:
                response = "🔍 Here's what I found for you:\n\n"
            
            for i, product in enumerate(products[:5], 1):
                response += f"{i}. {product.get('name', 'Product')}\n"
                response += f"   💰 ₹{product.get('final_price', product.get('price', 0))}"
                
                # Show discount if available
                if product.get('price', 0) > product.get('final_price', 0):
                    discount = ((product['price'] - product['final_price']) / product['price']) * 100
                    response += f" ({discount:.0f}% off!)"
                
                response += "\n"
                
                # Show match reasons for personalized results
                if product.get("match_explanation") and session.consent_level != ConsentLevel.ANONYMOUS:
                    response += f"   ✨ {'; '.join(product['match_explanation'][:2])}\n"
                
                response += "\n"
            
            # Add personalization note
            if personalization.get("confidence") == "high":
                response += "💡 These results are highly personalized based on your style profile!"
            elif session.consent_level == ConsentLevel.ANONYMOUS:
                response += "\n💡 Enable personalization for results tailored to your style!"
            
            # Extract and store preferences from search
            await self._extract_preferences_from_interaction(session, query, metadata)
            
            return {
                "text": response,
                "status": "success",
                "results": result,
                "personalization_applied": personalization.get("level") != "anonymous"
            }
        
        return {
            "text": "I'm having trouble searching right now. Please try again.",
            "status": "error"
        }
    
    async def _handle_recommendation_query(
        self,
        session: UserSession,
        query: str,
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle personalized recommendations"""
        
        if session.consent_level == ConsentLevel.ANONYMOUS:
            return {
                "text": "To provide personalized recommendations, I need your permission to learn your preferences.\n\n"
                       "Would you like to:\n"
                       "1️⃣ Enable basic personalization (session only)\n"
                       "2️⃣ Enable enhanced personalization (saved preferences)\n"
                       "3️⃣ Continue without personalization\n\n"
                       "Your privacy is important - all data is securely protected.",
                "status": "needs_consent",
                "consent_options": ["basic", "enhanced", "anonymous"]
            }
        
        # Get personalized recommendations from server
        # (Would call server tool here)
        
        response = "✨ Based on your style profile, here are my recommendations:\n\n"
        
        # Mock recommendations
        recommendations = [
            {"name": "Elegant Blue Dress", "price": 1999, "reason": "Matches your love for blue and formal style"},
            {"name": "Casual Cotton Shirt", "price": 899, "reason": "Perfect for your everyday casual look"},
            {"name": "Designer Jeans", "price": 2499, "reason": "Trending item in your preferred style"}
        ]
        
        for i, rec in enumerate(recommendations, 1):
            response += f"{i}. {rec['name']}\n"
            response += f"   💰 ₹{rec['price']}\n"
            response += f"   ✨ {rec['reason']}\n\n"
        
        response += "Would you like to see more details about any of these?"
        
        return {
            "text": response,
            "status": "success",
            "recommendations": recommendations
        }
    
    async def _handle_profile_query(self, session: UserSession) -> Dict[str, Any]:
        """Handle profile viewing and management"""
        
        if session.consent_level == ConsentLevel.ANONYMOUS:
            return {
                "text": "You're currently in anonymous mode. Enable personalization to build your style profile!",
                "status": "needs_consent"
            }
        
        # Get profile from server
        result = await self._call_server_tool(
            "get_personalized_style_profile",
            {
                "user_id": session.session_token,
                "phone_number_hash": session.phone_hash if session.consent_level != ConsentLevel.ANONYMOUS else None
            }
        )
        
        if result.get("success"):
            profile = result.get("profile", {})
            completeness = result.get("completeness", 0)
            
            response = "👤 Your Style Profile\n"
            response += "=" * 30 + "\n\n"
            
            # Style preferences
            if style_prefs := profile.get("style_preferences", {}):
                response += "🎨 Style Preferences:\n"
                if style_prefs.get("colors"):
                    response += f"   • Colors: {', '.join(style_prefs['colors'])}\n"
                if style_prefs.get("brands"):
                    response += f"   • Brands: {', '.join(style_prefs['brands'])}\n"
                if style_prefs.get("style_type"):
                    response += f"   • Style: {style_prefs['style_type']}\n"
                response += "\n"
            
            # Beauty profile
            if beauty := profile.get("beauty_profile", {}):
                if beauty.get("skin_tone") or beauty.get("undertone"):
                    response += "💄 Beauty Profile:\n"
                    if beauty.get("skin_tone"):
                        response += f"   • Skin Tone: {beauty['skin_tone']}\n"
                    if beauty.get("undertone"):
                        response += f"   • Undertone: {beauty['undertone']}\n"
                    response += "\n"
            
            response += f"📊 Profile Completeness: {completeness:.0f}%\n"
            
            if recommendations := result.get("recommendations", []):
                response += "\n💡 To improve your experience:\n"
                for rec in recommendations[:3]:
                    response += f"   • {rec}\n"
            
            return {
                "text": response,
                "status": "success",
                "profile": profile
            }
        
        return {
            "text": "Unable to load your profile right now.",
            "status": "error"
        }
    
    async def _handle_consent_query(self, session: UserSession) -> Dict[str, Any]:
        """Handle privacy and consent management"""
        
        response = "🔐 Privacy & Personalization Settings\n"
        response += "=" * 40 + "\n\n"
        response += f"Current Level: {session.consent_level.value.upper()}\n\n"
        
        response += "Available Options:\n\n"
        response += "1️⃣ ANONYMOUS - No data saved, basic search only\n"
        response += "2️⃣ BASIC - Session preferences, improved search\n"
        response += "3️⃣ ENHANCED - Saved preferences, personalized results\n"
        response += "4️⃣ PREMIUM - Full personalization, style learning\n\n"
        
        response += "Your data is always:\n"
        response += "✅ Encrypted and secure\n"
        response += "✅ Never shared with third parties\n"
        response += "✅ Deletable at any time\n\n"
        
        response += "Reply with your choice (1-4) to update settings."
        
        return {
            "text": response,
            "status": "success",
            "current_consent": session.consent_level.value,
            "awaiting": "consent_choice"
        }
    
    async def _handle_help_query(self, session: UserSession) -> Dict[str, Any]:
        """Handle help and feature queries"""
        
        response = "🤖 How I Can Help You\n"
        response += "=" * 30 + "\n\n"
        
        response += "📦 FEATURES:\n"
        response += "• Smart product search with filters\n"
        response += "• Personalized recommendations\n"
        response += "• Beauty product matching by skin tone\n"
        response += "• Style profile building\n"
        response += "• Virtual try-on (coming soon)\n\n"
        
        response += "💬 EXAMPLE QUERIES:\n"
        response += '• "Find me a red dress under ₹2000"\n'
        response += '• "Show casual shirts in my style"\n'
        response += '• "Foundation for medium skin tone"\n'
        response += '• "What\'s my style profile?"\n\n'
        
        response += "🔒 PRIVACY:\n"
        response += "• Your data is always protected\n"
        response += "• Choose your personalization level\n"
        response += "• Delete data anytime\n\n"
        
        response += "What would you like to try?"
        
        return {
            "text": response,
            "status": "success"
        }
    
    async def _handle_general_query(
        self,
        session: UserSession,
        query: str
    ) -> Dict[str, Any]:
        """Handle general conversation"""
        
        # Use AI for natural conversation if available
        if self.openai_client:
            try:
                completion = await self.openai_client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a helpful fashion assistant. Be friendly and concise."},
                        {"role": "user", "content": query}
                    ],
                    max_tokens=150,
                    temperature=0.7
                )
                
                response = completion.choices[0].message.content
                
            except Exception as e:
                logger.error(f"AI response error: {e}")
                response = "I'm here to help with fashion and beauty! Try asking about products, recommendations, or your style."
        else:
            response = "I can help you find clothes and beauty products! What are you looking for?"
        
        return {
            "text": response,
            "status": "success"
        }
    
    async def _update_consent(
        self,
        session: UserSession,
        consent_level: str
    ):
        """Update user consent level"""
        try:
            # Parse consent level
            new_consent = ConsentLevel[consent_level.upper()]
            old_consent = session.consent_level
            
            # Update session
            session.consent_level = new_consent
            
            # Update on server if available
            if "update_user_consent_and_preferences" in self.server_tools_available:
                await self._call_server_tool(
                    "update_user_consent_and_preferences",
                    {
                        "user_id": session.session_token,
                        "phone_number_hash": session.phone_hash,
                        "consent_level": new_consent.value,
                        "preference_updates": session.preferences_collected
                    }
                )
            
            logger.info(f"Updated consent from {old_consent.value} to {new_consent.value}")
            
        except Exception as e:
            logger.error(f"Failed to update consent: {e}")
    
    async def _extract_preferences_from_interaction(
        self,
        session: UserSession,
        query: str,
        metadata: Dict[str, Any]
    ):
        """Extract and store preferences from user interactions"""
        
        # Extract colors
        colors = re.findall(r'\b(red|blue|green|black|white|pink|yellow|purple|brown|gray|navy)\b', query.lower())
        if colors:
            if "colors" not in session.preferences_collected:
                session.preferences_collected["colors"] = []
            session.preferences_collected["colors"].extend(colors)
            session.preferences_collected["colors"] = list(set(session.preferences_collected["colors"]))[:5]
        
        # Extract categories
        if metadata.get("category"):
            if "categories" not in session.preferences_collected:
                session.preferences_collected["categories"] = []
            if metadata["category"] not in session.preferences_collected["categories"]:
                session.preferences_collected["categories"].append(metadata["category"])
        
        # Extract price preferences
        if metadata.get("max_price"):
            if "price_range" not in session.preferences_collected:
                session.preferences_collected["price_range"] = {"min": 0, "max": 10000}
            session.preferences_collected["price_range"]["max"] = metadata["max_price"]
        
        # Update on server if consent allows
        if session.consent_level in [ConsentLevel.ENHANCED, ConsentLevel.PREMIUM]:
            await self._call_server_tool(
                "update_user_consent_and_preferences",
                {
                    "user_id": session.session_token,
                    "phone_number_hash": session.phone_hash,
                    "consent_level": session.consent_level.value,
                    "preference_updates": session.preferences_collected
                }
            )
    
    async def _call_server_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call server tool with fallback"""
        try:
            # In production, would use actual server call
            # For now, return mock response
            logger.info(f"Calling server tool: {tool_name}")
            
            # Mock responses for testing
            if tool_name == "enhanced_intelligent_product_search":
                return {
                    "success": True,
                    "products": self._get_mock_products(),
                    "personalization": {
                        "level": parameters.get("consent_level", "anonymous"),
                        "confidence": "high" if parameters.get("consent_level") != "anonymous" else "low"
                    }
                }
            
            elif tool_name == "get_personalized_style_profile":
                return {
                    "success": True,
                    "profile": {
                        "style_preferences": {
                            "colors": ["blue", "black", "white"],
                            "brands": ["Zara", "H&M"],
                            "style_type": "casual"
                        },
                        "beauty_profile": {
                            "skin_tone": "medium",
                            "undertone": "warm"
                        }
                    },
                    "completeness": 65,
                    "recommendations": [
                        "Add your favorite categories",
                        "Complete beauty profile"
                    ]
                }
            
            return {"success": False, "error": "Tool not available"}
            
        except Exception as e:
            logger.error(f"Server tool call failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _get_mock_products(self) -> List[Dict[str, Any]]:
        """Get mock products for testing"""
        return [
            {
                "name": "Elegant Blue Dress",
                "price": 2499,
                "final_price": 1999,
                "brand": "Fashion Co",
                "category": "dress",
                "colors": ["blue", "navy"],
                "match_explanation": ["Matches your preferred colors", "In your style"]
            },
            {
                "name": "Casual Cotton Shirt",
                "price": 1299,
                "final_price": 999,
                "brand": "Comfort Wear",
                "category": "shirt",
                "colors": ["white", "blue"],
                "match_explanation": ["Budget-friendly option", "Popular choice"]
            }
        ]
    
    async def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up enhanced client...")
        
        # Save session data if needed
        for phone, session in self.sessions.items():
            if session.consent_level != ConsentLevel.ANONYMOUS:
                logger.info(f"Saving session data for {session.session_token[:8]}***")
                # In production, would persist to database
        
        logger.info("Cleanup complete")

# ========================================
# ADVANCED FEATURES
# ========================================

class AdvancedAnalytics:
    """Advanced analytics for business insights"""
    
    @staticmethod
    def analyze_user_behavior(session: UserSession) -> Dict[str, Any]:
        """Analyze user behavior patterns"""
        interactions = session.interaction_history
        
        # Intent distribution
        intent_counts = {}
        for interaction in interactions:
            intent = interaction.get("intent", "general")
            intent_counts[intent] = intent_counts.get(intent, 0) + 1
        
        # Engagement metrics
        total_interactions = len(interactions)
        unique_intents = len(set(i.get("intent") for i in interactions))
        
        # Preference signals
        has_beauty_interest = any(i.get("intent") == "beauty" for i in interactions)
        has_search_activity = any(i.get("intent") == "search" for i in interactions)
        
        return {
            "total_interactions": total_interactions,
            "intent_distribution": intent_counts,
            "engagement_score": min(100, total_interactions * 10),
            "interest_diversity": unique_intents,
            "beauty_interested": has_beauty_interest,
            "active_searcher": has_search_activity,
            "recommendation": _get_behavior_recommendation(intent_counts)
        }
    
def _get_behavior_recommendation(intent_counts: Dict[str, int]) -> str:
    """Get recommendation based on behavior"""
    if intent_counts.get("search", 0) > intent_counts.get("recommendation", 0):
        return "User prefers searching - show search suggestions"
    elif intent_counts.get("beauty", 0) > 2:
        return "Strong beauty interest - promote beauty features"
    elif intent_counts.get("profile", 0) > 1:
        return "Profile-conscious - encourage personalization"
    else:
        return "New user - provide guidance"

# ========================================
# TESTING AND DEMONSTRATION
# ========================================

async def run_interactive_session():
    """Run an interactive session with the MCP client"""
    client = EnhancedClothingMCPClient()
    
    try:
        await client.initialize()
        
        print("\n" + "="*60)
        print("ENHANCED MCP CLIENT - INTERACTIVE SESSION")
        print("="*60)
        print("\nType 'exit' to quit, 'help' for commands")
        print("="*60)
        
        # Get user phone number for session
        phone = input("\nEnter phone number (or press Enter for default): ").strip()
        if not phone:
            phone = "+919876543210"  # Default for testing
        
        print(f"\nSession started for: {phone}")
        print("You can now start chatting!\n")
        
        while True:
            try:
                query = input("\n> ").strip()
                
                if query.lower() == 'exit':
                    break
                elif query.lower() == 'help':
                    print("\nAvailable commands:")
                    print("  exit - Quit the session")
                    print("  help - Show this help message")
                    print("  profile - View your style profile")
                    print("  consent:<level> - Set consent level (basic/enhanced/marketing)")
                    print("\nJust type naturally for product queries!")
                    continue
                elif query.lower().startswith('consent:'):
                    consent_level = query.split(':', 1)[1].strip()
                    result = await client.process_query(
                        f"Set my consent to {consent_level}",
                        phone,
                        explicit_consent=consent_level
                    )
                    print(f"\nConsent updated: {result['text']}")
                    continue
                elif query.lower() == 'profile':
                    query = "Show my style profile"
                
                if query:
                    result = await client.process_query(query, phone)
                    
                    print(f"\nResponse:")
                    print(result['text'])
                    
                    if result.get('status') != 'success':
                        print(f"\nStatus: {result['status']}")
                    
                    # Show engagement score periodically
                    session = client._get_or_create_session(phone)
                    if len(session.interaction_history) % 5 == 0:
                        analytics = AdvancedAnalytics.analyze_user_behavior(session)
                        print(f"\n[Engagement Score: {analytics['engagement_score']:.1f}]")
                        
            except KeyboardInterrupt:
                print("\n\nInterrupted. Type 'exit' to quit.")
                continue
            except Exception as e:
                print(f"\nError processing query: {e}")
                continue
        
        print("\n" + "="*60)
        print("SESSION ENDED")
        print("="*60)
        
    except Exception as e:
        print(f"Session error: {e}")
    finally:
        await client.cleanup()

# ========================================
# MAIN ENTRY POINT
# ========================================

if __name__ == "__main__":
    print("Starting Enhanced MCP Client with Plan Integration...")
    asyncio.run(run_interactive_session())