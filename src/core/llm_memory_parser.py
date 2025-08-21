"""
LLM-based Memory Parser for Mem0 to MongoDB sync
Uses OpenAI/Azure OpenAI to extract structured data from natural language memories
"""
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
import logging
from .openai_manager import OpenAIManager

logger = logging.getLogger(__name__)


class LLMMemoryParser:
    """
    Parses Mem0 memories using LLM to extract structured customer data
    """
    
    def __init__(self, openai_manager: OpenAIManager = None):
        self.openai_manager = openai_manager or OpenAIManager()
        self.system_prompt = self._create_system_prompt()
    
    def _create_system_prompt(self) -> str:
        """Create the system prompt for memory parsing"""
        return """You are a customer data extraction specialist. Your task is to analyze customer memories and extract structured information.

Extract the following categories of information from the provided memories:

1. Personal Information:
   - Full name
   - Email
   - Age
   - Gender
   - Location/City
   - Profession

2. Style Preferences:
   - Preferred colors
   - Favorite brands
   - Preferred sizes (with categories like shirt, pants, etc.)
   - Style types (casual, formal, ethnic, traditional, modern)
   - Fabric preferences
   - Occasion preferences

3. Buying Patterns:
   - Price range preferences
   - Budget consciousness (low/medium/high)
   - Purchase frequency
   - Seasonal patterns
   - Preferred categories

4. Customer Segments (identify if customer is):
   - vip (high value customer)
   - frequent_buyer
   - price_sensitive
   - trend_follower
   - brand_loyal
   - occasional_shopper
   - new_customer

5. Communication Insights:
   - Preferred language
   - Communication style
   - Message frequency preference

6. AI Insights:
   - Personality traits
   - Shopping motivations
   - Brand affinities
   - Price sensitivity (low/medium/high)
   - Decision making style (impulsive/deliberate/research-oriented)

7. Product Interactions:
   - Frequently mentioned products
   - Wishlist items
   - Items tried on
   - Purchase intentions

Return the extracted data as a JSON object matching the exact structure below. Use null for missing information:

{
    "personal_info": {
        "full_name": "string or null",
        "email": "string or null",
        "age": "number or null",
        "gender": "string or null",
        "location": "string or null",
        "city": "string or null",
        "profession": "string or null"
    },
    "style_preferences": {
        "preferred_colors": ["array of strings"],
        "favorite_brands": ["array of strings"],
        "preferred_sizes": {"category": "size"},
        "style_types": ["array of strings"],
        "fabric_preferences": ["array of strings"],
        "occasion_preferences": ["array of strings"]
    },
    "buying_patterns": {
        "preferred_price_range": {"min": number, "max": number},
        "budget_consciousness": "low/medium/high or null",
        "purchase_frequency": "string or null",
        "seasonal_patterns": ["array of strings"],
        "preferred_categories": ["array of strings"]
    },
    "segments": ["array of applicable segment strings"],
    "communication": {
        "preferred_language": "string",
        "message_frequency_preference": "low/medium/high"
    },
    "ai_insights": {
        "personality_traits": ["array of strings"],
        "shopping_motivations": ["array of strings"],
        "brand_affinities": ["array of strings"],
        "price_sensitivity": "low/medium/high or null",
        "decision_making_style": "string or null"
    },
    "interaction_summary": {
        "common_queries": ["array of strings"],
        "favorite_products": ["array of strings"],
        "wishlist_items": ["array of strings"]
    }
}

Important rules:
1. Only extract information explicitly stated or strongly implied in the memories
2. Don't make assumptions about missing data
3. Ensure all arrays are properly formatted even if empty
4. Maintain consistency in data types
5. Use lowercase for segment names
6. Extract actual brand names and product names when mentioned"""
    
    async def parse_memories(self, memories: List[Dict[str, Any]], phone_number: str) -> Dict[str, Any]:
        """
        Parse a list of Mem0 memories and extract structured data
        
        Args:
            memories: List of memory objects from Mem0
            phone_number: Customer's phone number
            
        Returns:
            Structured data ready for MongoDB update
        """
        try:
            # Format memories for LLM
            formatted_memories = self._format_memories(memories)
            
            if not formatted_memories:
                logger.info(f"No memories to parse for {phone_number}")
                return self._get_empty_profile()
            
            # Create the user prompt
            user_prompt = f"""Please analyze these customer memories and extract structured information:

Customer Phone: {phone_number}

Memories:
{formatted_memories}

Extract all relevant information according to the schema provided."""
            
            # Get Azure OpenAI client
            client = self.openai_manager.get_async_client()
            
            # Call LLM for extraction using Azure deployment
            response = await client.chat.completions.create(
                model=self.openai_manager.deployment_name,  # Use Azure deployment name
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,  # Low temperature for consistent extraction
                response_format={"type": "json_object"}
            )
            
            # Parse the response
            extracted_data = json.loads(response.choices[0].message.content)
            
            # Add metadata
            extracted_data["mem0_sync"] = {
                "last_sync": datetime.now(timezone.utc).isoformat(),
                "memories_count": len(memories),
                "sync_status": "completed"
            }
            
            # Validate and clean the data
            return self._validate_and_clean(extracted_data)
            
        except Exception as e:
            logger.error(f"Error parsing memories for {phone_number}: {e}")
            return self._get_empty_profile()
    
    def _format_memories(self, memories: List[Dict[str, Any]]) -> str:
        """Format memories for LLM processing"""
        formatted = []
        
        for i, memory in enumerate(memories, 1):
            memory_text = memory.get('memory', memory.get('text', ''))
            created_at = memory.get('created_at', 'Unknown date')
            
            formatted.append(f"{i}. [{created_at}] {memory_text}")
        
        return "\n".join(formatted)
    
    def _validate_and_clean(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean extracted data"""
        # Ensure all required fields exist
        cleaned_data = self._get_empty_profile()
        
        # Merge extracted data with defaults
        for key, value in data.items():
            if key in cleaned_data and isinstance(value, dict):
                cleaned_data[key].update(value)
            elif key in cleaned_data:
                cleaned_data[key] = value
        
        # Additional validation
        # Ensure segments is a list
        if not isinstance(cleaned_data.get("segments"), list):
            cleaned_data["segments"] = []
        
        # Validate segment values
        valid_segments = {
            "vip", "frequent_buyer", "price_sensitive", 
            "trend_follower", "brand_loyal", "occasional_shopper", 
            "new_customer"
        }
        cleaned_data["segments"] = [s for s in cleaned_data["segments"] if s in valid_segments]
        
        return cleaned_data
    
    def _get_empty_profile(self) -> Dict[str, Any]:
        """Return empty profile structure"""
        return {
            "personal_info": {
                "full_name": None,
                "email": None,
                "age": None,
                "gender": None,
                "location": None,
                "city": None,
                "profession": None
            },
            "style_preferences": {
                "preferred_colors": [],
                "favorite_brands": [],
                "preferred_sizes": {},
                "style_types": [],
                "fabric_preferences": [],
                "occasion_preferences": []
            },
            "buying_patterns": {
                "preferred_price_range": {"min": 0, "max": 0},
                "budget_consciousness": None,
                "purchase_frequency": None,
                "seasonal_patterns": [],
                "preferred_categories": []
            },
            "segments": [],
            "communication": {
                "preferred_language": "en",
                "message_frequency_preference": "medium"
            },
            "ai_insights": {
                "personality_traits": [],
                "shopping_motivations": [],
                "brand_affinities": [],
                "price_sensitivity": None,
                "decision_making_style": None
            },
            "interaction_summary": {
                "common_queries": [],
                "favorite_products": [],
                "wishlist_items": []
            },
            "mem0_sync": {
                "last_sync": None,
                "memories_count": 0,
                "sync_status": "pending"
            }
        }
    
    async def extract_single_fact(self, memory_text: str, fact_type: str) -> Any:
        """
        Extract a single fact from a memory
        Useful for real-time updates
        """
        prompts = {
            "name": "Extract the person's name from this text. Return only the name or null.",
            "email": "Extract the email address from this text. Return only the email or null.",
            "location": "Extract the location/city from this text. Return only the location or null.",
            "budget": "Extract the budget/price range from this text. Return as {\"min\": number, \"max\": number} or null.",
            "preference": "Extract style/color/brand preferences from this text. Return as a list of preferences."
        }
        
        if fact_type not in prompts:
            return None
        
        try:
            # Get Azure OpenAI client
            client = self.openai_manager.get_async_client()
            
            response = await client.chat.completions.create(
                model=self.openai_manager.deployment_name,  # Use Azure deployment
                messages=[
                    {"role": "system", "content": prompts[fact_type]},
                    {"role": "user", "content": memory_text}
                ],
                temperature=0.1,
                max_tokens=100
            )
            
            result = response.choices[0].message.content.strip()
            
            # Parse result based on type
            if fact_type == "budget" and result != "null":
                return json.loads(result)
            elif fact_type == "preference":
                return json.loads(result) if result.startswith("[") else []
            else:
                return None if result == "null" else result
                
        except Exception as e:
            logger.error(f"Error extracting {fact_type}: {e}")
            return None