"""
FollowUp Message Templates
Personalized message templates for different follow-up scenarios
"""
import logging
from typing import Dict, Any, Optional
from string import Template
import random

logger = logging.getLogger(__name__)


class FollowUpMessageTemplates:
    """Message template engine for follow-up messages"""
    
    def __init__(self):
        """Initialize message templates"""
        self.templates = {
            "cart_item_added": {
                "cart_gentle_reminder": [
                    Template("Hi $user_name! 👋 You left something special in your cart - the $product_name. It's still available and waiting for you! 🛍️"),
                    Template("Hey $user_name! Your $product_name is saved in your cart. Ready to make it yours? ✨"),
                    Template("Hi $user_name! Just a friendly reminder that the $product_name you loved is still in your cart. Don't miss out! 💫")
                ],
                "cart_urgency": [
                    Template("⏰ Hi $user_name! The $product_name in your cart is selling fast - only a few pieces left! Complete your purchase before it's gone. 🏃‍♀️"),
                    Template("🔔 $user_name, hurry! Your $product_name is in high demand. Stock is running low - secure yours now!"),
                    Template("⚡ Last chance, $user_name! The $product_name you selected is almost sold out. Order now to avoid disappointment!")
                ],
                "cart_discount_offer": [
                    Template("🎉 Special offer just for you, $user_name! Get 10% OFF on your $product_name. Use code SAVE10 at checkout. Valid for next 24 hours only!"),
                    Template("💝 $user_name, here's an exclusive discount! Save ₹${discount_amount} on your $product_name. Limited time offer - grab it now!"),
                    Template("🏷️ Good news, $user_name! We're offering FREE SHIPPING on your cart with $product_name. This weekend only!")
                ]
            },
            "order_placed": {
                "delivery_confirmation": [
                    Template("📦 Great news, $user_name! Your order #$order_id is on its way! Track your $product_name here: $tracking_link"),
                    Template("🚚 Hi $user_name! Your $product_name has been dispatched. Expected delivery: $delivery_date. Get ready to rock your new look!"),
                    Template("✅ Order update: Hi $user_name, your order #$order_id is out for delivery today! Our delivery partner will contact you.")
                ],
                "review_request": [
                    Template("⭐ Hi $user_name! How are you loving your $product_name? We'd love to hear your feedback. Share your review and help others shop better!"),
                    Template("💭 Hey $user_name! It's been a week since you received your $product_name. How's your experience? Your review matters to us!"),
                    Template("🌟 $user_name, did the $product_name meet your expectations? Take a moment to rate your purchase - your feedback helps us improve!")
                ],
                "review_reminder": [
                    Template("📝 Last reminder, $user_name! Share your thoughts about the $product_name. Your honest review helps our community make better choices."),
                    Template("💫 Hi $user_name! We noticed you haven't reviewed your $product_name yet. Your feedback is valuable - please take a moment to share!"),
                    Template("🎁 $user_name, review your $product_name and earn 50 reward points! Your opinion matters to future shoppers.")
                ]
            }
        }
        
        # Add contextual additions based on user data
        self.contextual_additions = {
            "location_based": {
                "Delhi": "Perfect for Delhi's weather! ☀️",
                "Mumbai": "Monsoon-ready material! 🌧️",
                "Bangalore": "Great for Bangalore's climate! 🌤️",
                "Chennai": "Breathable fabric for Chennai heat! 🌡️"
            },
            "time_based": {
                "morning": "Good morning! ☀️",
                "afternoon": "Good afternoon! 🌞",
                "evening": "Good evening! 🌆",
                "night": "Hope you had a great day! 🌙"
            },
            "category_based": {
                "tshirt": "Perfect for casual outings! 👕",
                "shirt": "Great for office or parties! 👔",
                "dress": "Stunning choice for any occasion! 👗",
                "jeans": "A wardrobe essential! 👖",
                "kurti": "Traditional yet trendy! 🥻"
            }
        }
        
    def get_template(self, event_type: str, template_name: str) -> Optional[Template]:
        """Get a specific template"""
        try:
            templates = self.templates.get(event_type, {}).get(template_name, [])
            if templates:
                # Return a random template from the list for variety
                return random.choice(templates)
            return None
        except Exception as e:
            logger.error(f"Error getting template: {e}")
            return None
            
    def render_template(self, template: Template, context: Dict[str, Any]) -> str:
        """Render a template with context"""
        try:
            # Prepare safe context with defaults
            safe_context = {
                "user_name": context.get("user_name", "there"),
                "product_name": self._get_product_description(context),
                "order_id": context.get("order_id", ""),
                "tracking_link": context.get("tracking_link", "Check your order status in app"),
                "delivery_date": context.get("delivery_date", "within 3-5 days"),
                "discount_amount": self._calculate_discount(context),
                "product_price": context.get("product", {}).get("price", 0)
            }
            
            # Render base message
            message = template.safe_substitute(**safe_context)
            
            # Add contextual additions
            message = self._add_contextual_elements(message, context)
            
            # Add call to action
            message = self._add_call_to_action(message, context)
            
            return message
            
        except Exception as e:
            logger.error(f"Error rendering template: {e}")
            return "We have an update for you! Please check your app."
            
    def _get_product_description(self, context: Dict[str, Any]) -> str:
        """Generate product description from context"""
        product = context.get("product", {})
        
        parts = []
        
        # Add color if available
        if product.get("color"):
            parts.append(product["color"])
            
        # Add category/name
        if product.get("name"):
            parts.append(product["name"])
        elif product.get("category"):
            parts.append(product["category"])
        else:
            parts.append("item")
            
        # Add size if available
        if product.get("size"):
            parts.append(f"(Size {product['size']})")
            
        return " ".join(parts)
        
    def _calculate_discount(self, context: Dict[str, Any]) -> int:
        """Calculate discount amount"""
        product = context.get("product", {})
        price = product.get("price", 0)
        
        # 10% discount
        return int(price * 0.1)
        
    def _add_contextual_elements(self, message: str, context: Dict[str, Any]) -> str:
        """Add contextual elements to message"""
        additions = []
        
        # Add location-based context
        location = context.get("user_location", "")
        if location in self.contextual_additions["location_based"]:
            additions.append(self.contextual_additions["location_based"][location])
            
        # Add time-based greeting
        from datetime import datetime
        hour = datetime.now().hour
        if 5 <= hour < 12:
            time_period = "morning"
        elif 12 <= hour < 17:
            time_period = "afternoon"
        elif 17 <= hour < 21:
            time_period = "evening"
        else:
            time_period = "night"
            
        # Don't add time greeting if it's already in the message
        if time_period not in message.lower():
            additions.append(self.contextual_additions["time_based"][time_period])
            
        # Add category-based context
        category = context.get("product", {}).get("category", "").lower()
        if category in self.contextual_additions["category_based"]:
            additions.append(self.contextual_additions["category_based"][category])
            
        # Add stock info if low
        stock = context.get("product", {}).get("stock", 10)
        if stock < 5:
            additions.append(f"Only {stock} left in stock! 🔥")
            
        # Combine additions
        if additions:
            return message + " " + " ".join(additions)
            
        return message
        
    def _add_call_to_action(self, message: str, context: Dict[str, Any]) -> str:
        """Add appropriate call to action"""
        event_type = context.get("event_type", "")
        template_name = context.get("template_name", "")
        
        cta_map = {
            "cart_gentle_reminder": "\n\n👉 Reply 'CART' to view your cart",
            "cart_urgency": "\n\n👉 Reply 'BUY' to complete your order",
            "cart_discount_offer": "\n\n👉 Reply 'DISCOUNT' to apply offer",
            "delivery_confirmation": "\n\n📱 Reply 'TRACK' for live tracking",
            "review_request": "\n\n⭐ Reply 'REVIEW' to share feedback",
            "review_reminder": "\n\n💬 Reply with your rating (1-5 stars)"
        }
        
        # Add CTA if available
        if template_name in cta_map:
            return message + cta_map[template_name]
            
        return message
        
    def get_opt_out_message(self) -> str:
        """Get opt-out instruction message"""
        return "\n\n🔕 Reply 'STOP' to unsubscribe from updates"
        
    def format_with_emojis(self, message: str) -> str:
        """Add relevant emojis to message"""
        emoji_map = {
            "cart": "🛒",
            "order": "📦",
            "delivery": "🚚",
            "review": "⭐",
            "discount": "🏷️",
            "hurry": "⏰",
            "love": "❤️",
            "thank": "🙏"
        }
        
        for word, emoji in emoji_map.items():
            if word in message.lower() and emoji not in message:
                message = message.replace(word, f"{word} {emoji}")
                
        return message