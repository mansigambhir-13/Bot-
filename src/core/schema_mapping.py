"""
Schema Mapping Configuration
Defines mappings between MongoDB, Session, and Mem0 schemas
"""
from typing import Dict, Any, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class SchemaMapper:
    """Handles schema mapping between different data sources"""
    
    # MongoDB to Session mappings
    MONGODB_TO_SESSION = {
        # User collection mappings
        "users.name": "user_data.user_info.name",
        "users.email": "user_data.user_info.email",
        "users.personal_info.location": "user_data.user_info.location",
        "users.personal_info.age_group": "user_data.user_physical_profile.age_group",
        "users.personal_info.gender": "user_data.user_physical_profile.gender",
        "users.personal_info.occupation": "user_data.user_physical_profile.occupation",
        "users.total_orders": "user_data.user_purchase_pattern.total_purchases",
        "users.total_spent": "user_data.user_purchase_pattern.lifetime_value",
        "users.first_purchase_date": "user_data.user_purchase_pattern.first_purchase_date",
        "users.last_active": "user_data.user_activity.last_active",
        "users.addresses": "user_data.addresses",
        "users.whatsapp_opt_in": "user_data.user_info.whatsapp_opt_in",
        
        # Customer profile mappings
        "customer_profiles.segments": "user_data.user_segments",
        "customer_profiles.loyalty_score": "user_data.loyalty_metrics.score",
        "customer_profiles.average_order_value": "user_data.user_purchase_pattern.average_order_value",
        "customer_profiles.style_preferences.preferred_colors": "user_data.user_behavioural_pattern.color_preferences",
        "customer_profiles.style_preferences.favorite_brands": "user_data.user_purchase_pattern.preferred_brands",
        "customer_profiles.style_preferences.preferred_sizes": "user_data.user_physical_profile.sizes",
        "customer_profiles.style_preferences.style_types": "user_data.user_behavioural_pattern.style_preference",
        "customer_profiles.buying_patterns.preferred_price_range": "user_data.user_purchase_pattern.price_range",
        "customer_profiles.buying_patterns.purchase_frequency": "user_data.user_purchase_pattern.purchase_frequency",
        "customer_profiles.buying_patterns.preferred_categories": "user_data.user_purchase_pattern.frequent_categories",
        "customer_profiles.ai_insights.price_sensitivity": "user_data.user_behavioural_pattern.price_sensitivity",
        "customer_profiles.ai_insights.decision_making_style": "user_data.user_behavioural_pattern.decision_style",
        "customer_profiles.communication.preferred_language": "user_data.user_preferences.language",
        "customer_profiles.communication.message_frequency_preference": "user_data.user_preferences.message_frequency"
    }
    
    # Mem0 extraction patterns to MongoDB mappings
    MEM0_TO_MONGODB = {
        # Personal information
        "Customer name": "users.name",
        "Email": "users.email",
        "Phone number": "users.phone_number",
        "Delivery location": "users.personal_info.location",
        "Location": "users.personal_info.location",
        "Age group": "users.personal_info.age_group",
        "Gender": "users.personal_info.gender",
        "Occupation": "users.personal_info.occupation",
        
        # Style preferences
        "Prefers color": "customer_profiles.style_preferences.preferred_colors",
        "Preferred colors": "customer_profiles.style_preferences.preferred_colors",
        "Favorite color": "customer_profiles.style_preferences.preferred_colors",
        "Brand preference": "customer_profiles.style_preferences.favorite_brands",
        "Favorite brands": "customer_profiles.style_preferences.favorite_brands",
        "Size in": "customer_profiles.style_preferences.preferred_sizes",
        "Wears size": "customer_profiles.style_preferences.preferred_sizes",
        "Style preference": "customer_profiles.style_preferences.style_types",
        "Material preference": "customer_profiles.style_preferences.fabric_preferences",
        "Occasion preference": "customer_profiles.style_preferences.occasion_preferences",
        
        # Shopping behavior
        "Shopping frequency": "customer_profiles.buying_patterns.purchase_frequency",
        "Budget preference": "customer_profiles.buying_patterns.preferred_price_range",
        "Price range": "customer_profiles.buying_patterns.preferred_price_range",
        "Shopping time": "customer_profiles.communication.preferred_communication_times",
        "Preferred shopping time": "customer_profiles.communication.preferred_communication_times",
        "Decision style": "customer_profiles.ai_insights.decision_making_style",
        "Shopping behavior": "customer_profiles.ai_insights.shopping_motivations",
        
        # Communication preferences
        "Communication preference": "customer_profiles.communication.channel_preference",
        "Preferred contact hours": "customer_profiles.communication.preferred_communication_times",
        "Message frequency": "customer_profiles.communication.message_frequency_preference",
        "Language preference": "customer_profiles.communication.preferred_language",
        
        # Segments and insights
        "Customer type": "customer_profiles.segments",
        "Shopping persona": "customer_profiles.ai_insights.persona",
        "Price sensitivity": "customer_profiles.ai_insights.price_sensitivity",
        "Brand loyalty": "customer_profiles.ai_insights.brand_loyalty",
        "Values": "customer_profiles.ai_insights.shopping_motivations"
    }
    
    # Session to MongoDB reverse mappings (for updates)
    SESSION_TO_MONGODB = {
        # User info updates
        "user_data.user_info.name": "users.name",
        "user_data.user_info.email": "users.email",
        "user_data.user_info.location": "users.personal_info.location",
        
        # Purchase patterns updates
        "user_data.user_purchase_pattern.total_purchases": "users.total_orders",
        "user_data.user_purchase_pattern.lifetime_value": "users.total_spent",
        
        # Profile updates
        "user_data.user_segments": "customer_profiles.segments",
        "user_data.loyalty_metrics.score": "customer_profiles.loyalty_score",
        "user_data.user_behavioural_pattern.style_preference": "customer_profiles.style_preferences.style_types",
        "user_data.user_purchase_pattern.preferred_brands": "customer_profiles.style_preferences.favorite_brands"
    }
    
    @classmethod
    def map_value(cls, source_path: str, value: Any, mapping_dict: Dict[str, str]) -> Optional[Tuple[str, Any]]:
        """
        Map a value from source path to destination path
        
        Args:
            source_path: Source field path (e.g., "users.name")
            value: Value to map
            mapping_dict: Mapping dictionary to use
            
        Returns:
            Tuple of (destination_path, value) or None
        """
        if source_path in mapping_dict:
            dest_path = mapping_dict[source_path]
            return (dest_path, value)
        return None
    
    @classmethod
    def extract_mem0_field(cls, memory_text: str) -> List[Tuple[str, Any]]:
        """
        Extract field mappings from Mem0 memory text
        
        Args:
            memory_text: Raw memory text from Mem0
            
        Returns:
            List of (mongodb_path, value) tuples
        """
        mappings = []
        
        # Process each potential mapping
        for mem0_key, mongo_path in cls.MEM0_TO_MONGODB.items():
            if mem0_key.lower() in memory_text.lower():
                # Extract value after the key
                # This is simplified - in practice would use more sophisticated parsing
                value = cls._extract_value_after_key(memory_text, mem0_key)
                if value:
                    mappings.append((mongo_path, value))
        
        return mappings
    
    @classmethod
    def _extract_value_after_key(cls, text: str, key: str) -> Optional[str]:
        """
        Extract value after a key in text
        
        Args:
            text: Full text
            key: Key to search for
            
        Returns:
            Extracted value or None
        """
        # Simple extraction logic - can be enhanced
        import re
        
        # Pattern to find key followed by : or is and then the value
        pattern = rf"{key}:?\s*(?:is\s+)?([^,\n]+)"
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            return match.group(1).strip()
        return None
    
    @classmethod
    def get_nested_value(cls, data: Dict[str, Any], path: str) -> Any:
        """
        Get value from nested dictionary using dot notation path
        
        Args:
            data: Dictionary to traverse
            path: Dot notation path (e.g., "user_data.user_info.name")
            
        Returns:
            Value at path or None
        """
        keys = path.split('.')
        current = data
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        
        return current
    
    @classmethod
    def set_nested_value(cls, data: Dict[str, Any], path: str, value: Any) -> bool:
        """
        Set value in nested dictionary using dot notation path
        
        Args:
            data: Dictionary to update
            path: Dot notation path
            value: Value to set
            
        Returns:
            True if successful
        """
        keys = path.split('.')
        current = data
        
        # Navigate to parent of target
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        # Set the value
        current[keys[-1]] = value
        return True
    
    @classmethod
    def validate_schema_alignment(cls, session_data: Dict[str, Any], user: Any, profile: Any) -> List[str]:
        """
        Validate that session data aligns with MongoDB data
        
        Args:
            session_data: Current session data
            user: User document from MongoDB
            profile: CustomerProfile document from MongoDB
            
        Returns:
            List of validation errors
        """
        errors = []
        
        # Check key fields alignment
        if user and user.name:
            session_name = cls.get_nested_value(session_data, "user_data.user_info.name")
            if session_name != user.name:
                errors.append(f"Name mismatch: session='{session_name}' vs db='{user.name}'")
        
        if profile and profile.segments:
            session_segments = cls.get_nested_value(session_data, "user_data.user_segments")
            if set(session_segments or []) != set(profile.segments):
                errors.append(f"Segments mismatch: session={session_segments} vs db={profile.segments}")
        
        return errors


# Singleton instance
_mapper_instance = None

def get_schema_mapper() -> SchemaMapper:
    """Get singleton schema mapper instance"""
    global _mapper_instance
    if _mapper_instance is None:
        _mapper_instance = SchemaMapper()
    return _mapper_instance