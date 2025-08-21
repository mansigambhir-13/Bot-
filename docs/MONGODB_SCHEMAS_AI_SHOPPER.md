# MongoDB Schemas for AI Personal Shopper

This document outlines the comprehensive MongoDB schema design for the AI Personal Shopper system with hyper-personalization capabilities. The system supports infinite memory, CRM auto-building, smart follow-ups, and customer segmentation.

## Table of Contents
1. [Customer Schema](#customer-schema)
2. [ShoppingCart Schema](#shoppingcart-schema)
3. [FollowUpTask Schema](#followuptask-schema)
4. [Order Schema](#order-schema)
5. [InteractionLog Schema](#interactionlog-schema)
6. [Campaign Schema](#campaign-schema)
7. [ProductReview Schema](#productreview-schema)
8. [CustomerSegment Schema](#customersegment-schema)

## Customer Schema

Enhanced customer profile with AI insights, buying patterns, and infinite memory support.

```python
from datetime import datetime
from typing import List, Optional, Dict, Any
from beanie import Document, Link
from pydantic import Field, EmailStr
from enum import Enum

class CustomerStatus(str, Enum):
    NEW = "new"
    ACTIVE = "active"
    VIP = "vip"
    CHURNED = "churned"
    RE_ENGAGED = "re_engaged"

class AIPersona(str, Enum):
    BARGAIN_HUNTER = "bargain_hunter"
    PREMIUM_BUYER = "premium_buyer"
    TREND_FOLLOWER = "trend_follower"
    BRAND_LOYALIST = "brand_loyalist"
    IMPULSE_BUYER = "impulse_buyer"
    RESEARCH_DRIVEN = "research_driven"
    SUSTAINABLE_SHOPPER = "sustainable_shopper"

class Customer(Document):
    # Basic Information
    phone_number: str = Field(..., unique=True)
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    whatsapp_opt_in: bool = True
    
    # Contact & Address
    addresses: List[Dict[str, Any]] = Field(default_factory=list)
    # Example address structure:
    # {
    #     "type": "home/office",
    #     "line1": "123 Main St",
    #     "line2": "Apt 4B",
    #     "city": "Mumbai",
    #     "state": "Maharashtra",
    #     "pincode": "400001",
    #     "country": "India",
    #     "is_default": True
    # }
    
    # AI-Driven Insights
    ai_persona: Optional[AIPersona] = None
    personality_traits: Dict[str, float] = Field(default_factory=dict)
    # Example: {"price_sensitive": 0.8, "quality_focused": 0.9, "trend_conscious": 0.6}
    
    # Preferences & Attributes
    style_preferences: Dict[str, Any] = Field(default_factory=dict)
    # Example: {
    #     "preferred_fit": ["slim", "regular"],
    #     "favorite_colors": ["blue", "black", "white"],
    #     "preferred_brands": ["Zara", "H&M"],
    #     "size_chart": {"shirts": "M", "pants": "32", "shoes": "9"}
    # }
    
    # Behavioral Patterns
    buying_patterns: Dict[str, Any] = Field(default_factory=dict)
    # Example: {
    #     "avg_order_value": 2500,
    #     "purchase_frequency": "monthly",
    #     "preferred_time": "evening",
    #     "device_preference": "mobile",
    #     "decision_speed": "fast"
    # }
    
    # Engagement Metrics
    engagement_score: float = Field(default=0.0, ge=0.0, le=100.0)
    lifetime_value: float = Field(default=0.0)
    churn_risk_score: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Segmentation
    segments: List[str] = Field(default_factory=list)
    # Example: ["high_value", "frequent_buyer", "mobile_first"]
    
    # Communication Preferences
    communication_preferences: Dict[str, Any] = Field(default_factory=dict)
    # Example: {
    #     "preferred_language": "en",
    #     "message_frequency": "weekly",
    #     "preferred_content": ["new_arrivals", "sales", "style_tips"],
    #     "quiet_hours": {"start": "22:00", "end": "09:00"}
    # }
    
    # Status & Lifecycle
    status: CustomerStatus = Field(default=CustomerStatus.NEW)
    acquisition_channel: Optional[str] = None
    referral_code: Optional[str] = None
    referred_by: Optional[str] = None  # Phone number of referrer
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_active: datetime = Field(default_factory=datetime.utcnow)
    last_purchase: Optional[datetime] = None
    
    # Memory Integration
    mem0_user_id: Optional[str] = None  # Link to Mem0 infinite memory
    total_memories: int = Field(default=0)
    memory_summary: Dict[str, Any] = Field(default_factory=dict)
    
    class Settings:
        name = "customers"
        indexes = [
            "phone_number",
            "email",
            "status",
            "segments",
            ("lifetime_value", -1),
            ("last_active", -1),
            ("churn_risk_score", -1)
        ]

# Example usage:
customer = Customer(
    phone_number="+919876543210",
    name="Priya Sharma",
    email="priya.sharma@example.com",
    addresses=[{
        "type": "home",
        "line1": "45 MG Road",
        "city": "Bangalore",
        "state": "Karnataka",
        "pincode": "560001",
        "country": "India",
        "is_default": True
    }],
    ai_persona=AIPersona.PREMIUM_BUYER,
    personality_traits={
        "price_sensitive": 0.3,
        "quality_focused": 0.9,
        "trend_conscious": 0.7,
        "brand_loyalty": 0.8
    },
    style_preferences={
        "preferred_fit": ["slim", "tailored"],
        "favorite_colors": ["navy", "white", "burgundy"],
        "preferred_brands": ["Tommy Hilfiger", "Calvin Klein"],
        "size_chart": {"shirts": "S", "dresses": "M", "shoes": "7"}
    },
    buying_patterns={
        "avg_order_value": 5500,
        "purchase_frequency": "bi-weekly",
        "preferred_time": "lunch_break",
        "device_preference": "mobile",
        "decision_speed": "moderate"
    },
    engagement_score=85.5,
    lifetime_value=125000,
    segments=["vip", "brand_loyalist", "mobile_shopper"],
    status=CustomerStatus.VIP
)
```

## ShoppingCart Schema

Track cart items with abandonment analytics and recovery strategies.

```python
class CartStatus(str, Enum):
    ACTIVE = "active"
    ABANDONED = "abandoned"
    CONVERTED = "converted"
    EXPIRED = "expired"

class ShoppingCart(Document):
    customer_id: str = Field(..., index=True)  # Phone number
    session_id: str = Field(..., unique=True)
    
    # Cart Items
    items: List[Dict[str, Any]] = Field(default_factory=list)
    # Example item structure:
    # {
    #     "sku": "SHIRT-001",
    #     "name": "Cotton Formal Shirt",
    #     "quantity": 2,
    #     "size": "M",
    #     "color": "Blue",
    #     "price": 1500,
    #     "discount_percent": 10,
    #     "final_price": 1350,
    #     "image_url": "https://...",
    #     "added_at": datetime,
    #     "viewed_count": 5,
    #     "ai_recommendation": True
    # }
    
    # Cart Analytics
    total_items: int = Field(default=0)
    subtotal: float = Field(default=0.0)
    discount_amount: float = Field(default=0.0)
    total_amount: float = Field(default=0.0)
    
    # Abandonment Tracking
    status: CartStatus = Field(default=CartStatus.ACTIVE)
    abandonment_reason: Optional[str] = None
    recovery_attempts: int = Field(default=0)
    last_recovery_attempt: Optional[datetime] = None
    
    # AI Insights
    abandonment_probability: float = Field(default=0.0, ge=0.0, le=1.0)
    recommended_discount: Optional[float] = None
    recovery_message_sent: bool = Field(default=False)
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    abandoned_at: Optional[datetime] = None
    converted_at: Optional[datetime] = None
    expires_at: datetime  # Set to created_at + 30 days
    
    # Conversion
    converted_order_id: Optional[str] = None
    
    class Settings:
        name = "shopping_carts"
        indexes = [
            "customer_id",
            "session_id",
            "status",
            ("abandonment_probability", -1),
            ("created_at", -1),
            ("updated_at", -1)
        ]

# Example usage:
cart = ShoppingCart(
    customer_id="+919876543210",
    session_id="session_123abc",
    items=[{
        "sku": "DRESS-045",
        "name": "Summer Floral Dress",
        "quantity": 1,
        "size": "M",
        "color": "Pink",
        "price": 2500,
        "discount_percent": 20,
        "final_price": 2000,
        "image_url": "https://storage.example.com/dress-045.jpg",
        "added_at": datetime.utcnow(),
        "viewed_count": 8,
        "ai_recommendation": True
    }],
    total_items=1,
    subtotal=2500,
    discount_amount=500,
    total_amount=2000,
    abandonment_probability=0.3,
    expires_at=datetime.utcnow() + timedelta(days=30)
)
```

## FollowUpTask Schema

Automated follow-up system for cart abandonment and review requests.

```python
class FollowUpType(str, Enum):
    CART_ABANDONMENT = "cart_abandonment"
    REVIEW_REQUEST = "review_request"
    REORDER_REMINDER = "reorder_reminder"
    BACK_IN_STOCK = "back_in_stock"
    PRICE_DROP = "price_drop"
    BIRTHDAY_WISH = "birthday_wish"
    LOYALTY_REWARD = "loyalty_reward"

class FollowUpStatus(str, Enum):
    SCHEDULED = "scheduled"
    SENT = "sent"
    CLICKED = "clicked"
    CONVERTED = "converted"
    FAILED = "failed"
    CANCELLED = "cancelled"

class FollowUpTask(Document):
    customer_id: str = Field(..., index=True)
    type: FollowUpType
    status: FollowUpStatus = Field(default=FollowUpStatus.SCHEDULED)
    
    # Context Data
    context: Dict[str, Any] = Field(default_factory=dict)
    # For cart_abandonment: {"cart_id": "...", "items": [...], "discount_offered": 10}
    # For review_request: {"order_id": "...", "product_sku": "...", "product_name": "..."}
    # For reorder_reminder: {"last_order_id": "...", "recommended_products": [...]}
    
    # Message Content
    message_template: str
    personalized_message: Optional[str] = None
    media_urls: List[str] = Field(default_factory=list)
    
    # Scheduling
    scheduled_for: datetime
    sent_at: Optional[datetime] = None
    
    # Engagement Tracking
    clicked_at: Optional[datetime] = None
    converted_at: Optional[datetime] = None
    conversion_value: Optional[float] = None
    
    # AI Optimization
    optimal_send_time: Optional[datetime] = None
    engagement_probability: float = Field(default=0.5, ge=0.0, le=1.0)
    message_variant: Optional[str] = None  # A/B testing
    
    # Retry Logic
    retry_count: int = Field(default=0)
    max_retries: int = Field(default=3)
    last_error: Optional[str] = None
    
    class Settings:
        name = "follow_up_tasks"
        indexes = [
            "customer_id",
            "type",
            "status",
            ("scheduled_for", 1),
            ("sent_at", -1),
            [("customer_id", 1), ("type", 1), ("status", 1)]
        ]

# Example usage:
follow_up = FollowUpTask(
    customer_id="+919876543210",
    type=FollowUpType.CART_ABANDONMENT,
    context={
        "cart_id": "cart_123",
        "items": ["Summer Dress", "Denim Jacket"],
        "cart_value": 4500,
        "discount_offered": 15,
        "abandonment_time": "2_hours_ago"
    },
    message_template="Hi {name}! You left some amazing items in your cart 🛒",
    scheduled_for=datetime.utcnow() + timedelta(hours=2),
    optimal_send_time=datetime.utcnow() + timedelta(hours=3),
    engagement_probability=0.75
)
```

## Order Schema

Enhanced order tracking with customer context and analytics.

```python
class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"
    REFUNDED = "refunded"

class PaymentMethod(str, Enum):
    COD = "cod"
    RAZORPAY = "razorpay"
    UPI = "upi"
    CARD = "card"
    WALLET = "wallet"
    NET_BANKING = "net_banking"

class Order(Document):
    order_id: str = Field(..., unique=True)
    customer_id: str = Field(..., index=True)
    
    # Order Items
    items: List[Dict[str, Any]] = Field(default_factory=list)
    # Enhanced item structure with AI insights:
    # {
    #     "sku": "SHIRT-001",
    #     "name": "Cotton Formal Shirt",
    #     "quantity": 2,
    #     "size": "M",
    #     "color": "Blue",
    #     "price": 1500,
    #     "discount_percent": 10,
    #     "final_price": 1350,
    #     "image_url": "https://...",
    #     "ai_recommended": True,
    #     "recommendation_score": 0.92,
    #     "from_wishlist": False
    # }
    
    # Pricing
    subtotal: float
    discount_amount: float = Field(default=0.0)
    shipping_charge: float = Field(default=0.0)
    tax_amount: float = Field(default=0.0)
    total_amount: float
    
    # Payment
    payment_method: PaymentMethod
    payment_status: str = Field(default="pending")
    payment_id: Optional[str] = None
    razorpay_order_id: Optional[str] = None
    
    # Delivery
    delivery_address: Dict[str, Any]
    estimated_delivery: Optional[datetime] = None
    actual_delivery: Optional[datetime] = None
    tracking_number: Optional[str] = None
    courier_partner: Optional[str] = None
    
    # Status & Timestamps
    status: OrderStatus = Field(default=OrderStatus.PENDING)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Customer Context
    customer_context: Dict[str, Any] = Field(default_factory=dict)
    # Example: {
    #     "order_number": 5,  # This is customer's 5th order
    #     "days_since_last_order": 45,
    #     "usual_order_value": 3500,
    #     "preferred_payment": "razorpay",
    #     "loyalty_points_earned": 225,
    #     "referred_by_campaign": "summer_sale_2024"
    # }
    
    # AI Analytics
    fraud_score: float = Field(default=0.0, ge=0.0, le=1.0)
    return_probability: float = Field(default=0.0, ge=0.0, le=1.0)
    customer_satisfaction_prediction: float = Field(default=0.8, ge=0.0, le=1.0)
    
    # Notes & Feedback
    customer_notes: Optional[str] = None
    internal_notes: Optional[str] = None
    feedback_collected: bool = Field(default=False)
    
    class Settings:
        name = "orders"
        indexes = [
            "order_id",
            "customer_id",
            "status",
            "payment_status",
            ("created_at", -1),
            [("customer_id", 1), ("created_at", -1)]
        ]

# Example usage:
order = Order(
    order_id="ORD-2024-0001",
    customer_id="+919876543210",
    items=[{
        "sku": "SHIRT-001",
        "name": "Cotton Formal Shirt",
        "quantity": 2,
        "size": "M",
        "color": "Blue",
        "price": 1500,
        "discount_percent": 10,
        "final_price": 1350,
        "image_url": "https://storage.example.com/shirt-001.jpg",
        "ai_recommended": True,
        "recommendation_score": 0.92
    }],
    subtotal=3000,
    discount_amount=300,
    shipping_charge=0,
    tax_amount=150,
    total_amount=2850,
    payment_method=PaymentMethod.RAZORPAY,
    delivery_address={
        "line1": "45 MG Road",
        "city": "Bangalore",
        "state": "Karnataka",
        "pincode": "560001"
    },
    customer_context={
        "order_number": 5,
        "days_since_last_order": 32,
        "usual_order_value": 3500,
        "loyalty_points_earned": 285
    }
)
```

## InteractionLog Schema

Track all customer interactions for building comprehensive CRM profiles.

```python
class InteractionType(str, Enum):
    MESSAGE_RECEIVED = "message_received"
    MESSAGE_SENT = "message_sent"
    IMAGE_SHARED = "image_shared"
    PRODUCT_VIEWED = "product_viewed"
    PRODUCT_INQUIRED = "product_inquired"
    CART_UPDATED = "cart_updated"
    ORDER_PLACED = "order_placed"
    FEEDBACK_GIVEN = "feedback_given"
    COMPLAINT_RAISED = "complaint_raised"
    CAMPAIGN_ENGAGED = "campaign_engaged"

class InteractionLog(Document):
    customer_id: str = Field(..., index=True)
    session_id: str = Field(..., index=True)
    interaction_type: InteractionType
    
    # Interaction Details
    content: Dict[str, Any] = Field(default_factory=dict)
    # Example for message: {"text": "Show me blue shirts", "intent": "product_search"}
    # Example for product_viewed: {"sku": "SHIRT-001", "view_duration": 45, "source": "recommendation"}
    
    # AI Analysis
    sentiment: Optional[str] = None  # positive, negative, neutral
    intent: Optional[str] = None
    entities_extracted: List[Dict[str, Any]] = Field(default_factory=list)
    # Example: [{"type": "color", "value": "blue"}, {"type": "product", "value": "shirt"}]
    
    # Context
    conversation_stage: Optional[str] = None
    # Example: "browsing", "considering", "negotiating", "purchasing"
    
    # Response
    bot_response: Optional[Dict[str, Any]] = None
    response_time_ms: Optional[int] = None
    
    # Metadata
    channel: str = Field(default="whatsapp")
    device_info: Optional[Dict[str, Any]] = None
    location_info: Optional[Dict[str, Any]] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "interaction_logs"
        indexes = [
            "customer_id",
            "session_id",
            "interaction_type",
            ("created_at", -1),
            [("customer_id", 1), ("created_at", -1)]
        ]

# Example usage:
interaction = InteractionLog(
    customer_id="+919876543210",
    session_id="session_456def",
    interaction_type=InteractionType.MESSAGE_RECEIVED,
    content={
        "text": "I'm looking for a dress for my friend's wedding",
        "media_type": None
    },
    sentiment="positive",
    intent="product_search",
    entities_extracted=[
        {"type": "product", "value": "dress"},
        {"type": "occasion", "value": "wedding"},
        {"type": "recipient", "value": "self"}
    ],
    conversation_stage="browsing",
    bot_response={
        "message": "I'd love to help you find the perfect wedding dress!",
        "products_shown": 5,
        "filters_applied": ["occasion:wedding", "category:dress"]
    },
    response_time_ms=234
)
```

## Campaign Schema

Manage broadcast campaigns and personalized marketing.

```python
class CampaignType(str, Enum):
    PROMOTIONAL = "promotional"
    SEASONAL = "seasonal"
    REACTIVATION = "reactivation"
    LOYALTY = "loyalty"
    NEW_ARRIVAL = "new_arrival"
    FLASH_SALE = "flash_sale"
    PERSONALIZED = "personalized"

class CampaignStatus(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class Campaign(Document):
    campaign_id: str = Field(..., unique=True)
    name: str
    type: CampaignType
    status: CampaignStatus = Field(default=CampaignStatus.DRAFT)
    
    # Targeting
    target_segments: List[str] = Field(default_factory=list)
    # Example: ["vip", "dormant_30days", "cart_abandoners"]
    
    target_criteria: Dict[str, Any] = Field(default_factory=dict)
    # Example: {
    #     "lifetime_value": {"min": 10000},
    #     "last_purchase": {"days_ago": {"max": 60}},
    #     "preferred_categories": ["dresses", "ethnic"]
    # }
    
    excluded_customers: List[str] = Field(default_factory=list)
    
    # Content
    message_template: str
    media_urls: List[str] = Field(default_factory=list)
    call_to_action: Optional[str] = None
    landing_url: Optional[str] = None
    
    # Personalization
    enable_ai_personalization: bool = Field(default=True)
    personalization_variables: List[str] = Field(default_factory=list)
    # Example: ["name", "preferred_category", "last_viewed_item"]
    
    # Scheduling
    scheduled_time: Optional[datetime] = None
    time_zone: str = Field(default="Asia/Kolkata")
    
    # Batch Processing
    batch_size: int = Field(default=100)
    delay_between_batches: int = Field(default=60)  # seconds
    
    # Analytics
    total_recipients: int = Field(default=0)
    messages_sent: int = Field(default=0)
    messages_delivered: int = Field(default=0)
    messages_read: int = Field(default=0)
    links_clicked: int = Field(default=0)
    conversions: int = Field(default=0)
    revenue_generated: float = Field(default=0.0)
    
    # A/B Testing
    variants: List[Dict[str, Any]] = Field(default_factory=list)
    # Example: [
    #     {"id": "A", "message": "Flash Sale!", "percentage": 50},
    #     {"id": "B", "message": "Limited Time Offer!", "percentage": 50}
    # ]
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    class Settings:
        name = "campaigns"
        indexes = [
            "campaign_id",
            "type",
            "status",
            ("scheduled_time", 1),
            ("created_at", -1)
        ]

# Example usage:
campaign = Campaign(
    campaign_id="CAMP-2024-SUMMER-001",
    name="Summer Collection Launch",
    type=CampaignType.NEW_ARRIVAL,
    target_segments=["vip", "frequent_buyers"],
    target_criteria={
        "lifetime_value": {"min": 5000},
        "preferred_categories": ["dresses", "tops", "swimwear"]
    },
    message_template="Hi {name}! 🌞 Our stunning summer collection is here!",
    media_urls=["https://storage.example.com/summer-banner.jpg"],
    call_to_action="Shop Now",
    enable_ai_personalization=True,
    personalization_variables=["name", "preferred_style"],
    scheduled_time=datetime.utcnow() + timedelta(days=1),
    variants=[
        {"id": "A", "message": "Summer Sale - 30% Off!", "percentage": 50},
        {"id": "B", "message": "New Summer Arrivals!", "percentage": 50}
    ]
)
```

## ProductReview Schema

Track product reviews and feedback for better recommendations.

```python
class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    FLAGGED = "flagged"

class ProductReview(Document):
    review_id: str = Field(..., unique=True)
    customer_id: str = Field(..., index=True)
    order_id: str = Field(..., index=True)
    product_sku: str = Field(..., index=True)
    
    # Review Content
    rating: int = Field(..., ge=1, le=5)
    title: Optional[str] = None
    comment: Optional[str] = None
    media_urls: List[str] = Field(default_factory=list)
    
    # Product Details at Time of Review
    product_name: str
    product_variant: Dict[str, Any] = Field(default_factory=dict)
    # Example: {"size": "M", "color": "Blue"}
    
    # Review Metadata
    verified_purchase: bool = Field(default=True)
    helpful_count: int = Field(default=0)
    not_helpful_count: int = Field(default=0)
    
    # AI Analysis
    sentiment_score: float = Field(default=0.0, ge=-1.0, le=1.0)
    topics_mentioned: List[str] = Field(default_factory=list)
    # Example: ["quality", "fit", "color", "value_for_money"]
    
    quality_insights: Dict[str, Any] = Field(default_factory=dict)
    # Example: {
    #     "fit": "runs_small",
    #     "material": "excellent",
    #     "durability": "good",
    #     "value": "worth_the_price"
    # }
    
    # Response
    merchant_response: Optional[str] = None
    merchant_responded_at: Optional[datetime] = None
    
    # Status
    status: ReviewStatus = Field(default=ReviewStatus.PENDING)
    moderation_notes: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "product_reviews"
        indexes = [
            "review_id",
            "customer_id",
            "product_sku",
            "order_id",
            "rating",
            "status",
            ("created_at", -1)
        ]

# Example usage:
review = ProductReview(
    review_id="REV-2024-0001",
    customer_id="+919876543210",
    order_id="ORD-2024-0001",
    product_sku="DRESS-045",
    rating=5,
    title="Perfect for the occasion!",
    comment="The dress fit perfectly and looked exactly like the pictures.",
    product_name="Summer Floral Dress",
    product_variant={"size": "M", "color": "Pink"},
    sentiment_score=0.95,
    topics_mentioned=["fit", "appearance", "quality"],
    quality_insights={
        "fit": "true_to_size",
        "material": "excellent",
        "appearance": "as_pictured"
    }
)
```

## CustomerSegment Schema

Dynamic customer segmentation for targeted marketing.

```python
class SegmentType(str, Enum):
    BEHAVIORAL = "behavioral"
    DEMOGRAPHIC = "demographic"
    PSYCHOGRAPHIC = "psychographic"
    GEOGRAPHIC = "geographic"
    CUSTOM = "custom"

class CustomerSegment(Document):
    segment_id: str = Field(..., unique=True)
    name: str
    description: str
    type: SegmentType
    
    # Segment Criteria
    criteria: Dict[str, Any]
    # Example: {
    #     "lifetime_value": {"min": 10000},
    #     "order_count": {"min": 5},
    #     "last_purchase": {"days_ago": {"max": 30}},
    #     "preferred_categories": {"contains": ["premium"]}
    # }
    
    # SQL/Query for Dynamic Segments
    query: Optional[str] = None
    is_dynamic: bool = Field(default=True)
    
    # Members
    member_count: int = Field(default=0)
    members_sample: List[str] = Field(default_factory=list)  # Sample customer IDs
    
    # Analytics
    avg_lifetime_value: float = Field(default=0.0)
    avg_order_value: float = Field(default=0.0)
    avg_purchase_frequency: float = Field(default=0.0)
    churn_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Marketing Performance
    campaign_engagement_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    conversion_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # AI Insights
    growth_trend: str = Field(default="stable")  # growing, declining, stable
    recommended_actions: List[str] = Field(default_factory=list)
    # Example: ["increase_engagement", "prevent_churn", "upsell_premium"]
    
    # Status
    is_active: bool = Field(default=True)
    auto_update: bool = Field(default=True)
    update_frequency: str = Field(default="daily")  # hourly, daily, weekly
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "customer_segments"
        indexes = [
            "segment_id",
            "name",
            "type",
            "is_active",
            ("member_count", -1),
            ("avg_lifetime_value", -1)
        ]

# Example usage:
segment = CustomerSegment(
    segment_id="SEG-VIP-2024",
    name="VIP Customers",
    description="High-value customers with frequent purchases",
    type=SegmentType.BEHAVIORAL,
    criteria={
        "lifetime_value": {"min": 50000},
        "order_count": {"min": 10},
        "last_purchase": {"days_ago": {"max": 60}},
        "churn_risk_score": {"max": 0.3}
    },
    member_count=342,
    avg_lifetime_value=75000,
    avg_order_value=4500,
    avg_purchase_frequency=2.5,
    campaign_engagement_rate=0.82,
    conversion_rate=0.45,
    growth_trend="growing",
    recommended_actions=["exclusive_previews", "loyalty_rewards", "personal_stylist"]
)
```

## Database Initialization

```python
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

async def init_database():
    # MongoDB connection
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    
    # Initialize Beanie with all document models
    await init_beanie(
        database=client.ai_personal_shopper,
        document_models=[
            Customer,
            ShoppingCart,
            FollowUpTask,
            Order,
            InteractionLog,
            Campaign,
            ProductReview,
            CustomerSegment
        ]
    )
    
    # Create indexes
    for model in [Customer, ShoppingCart, FollowUpTask, Order, 
                  InteractionLog, Campaign, ProductReview, CustomerSegment]:
        await model.create_indexes()
    
    return client
```

## Query Examples

### Find VIP customers who haven't purchased in 30 days
```python
from datetime import datetime, timedelta

vip_dormant = await Customer.find(
    Customer.status == CustomerStatus.VIP,
    Customer.last_purchase < datetime.utcnow() - timedelta(days=30)
).to_list()
```

### Get abandoned carts with high value
```python
high_value_abandoned = await ShoppingCart.find(
    ShoppingCart.status == CartStatus.ABANDONED,
    ShoppingCart.total_amount > 5000,
    ShoppingCart.abandonment_probability > 0.7
).sort(-ShoppingCart.total_amount).to_list()
```

### Schedule follow-ups for recent orders
```python
recent_orders = await Order.find(
    Order.status == OrderStatus.DELIVERED,
    Order.actual_delivery > datetime.utcnow() - timedelta(days=7),
    Order.feedback_collected == False
).to_list()

for order in recent_orders:
    follow_up = FollowUpTask(
        customer_id=order.customer_id,
        type=FollowUpType.REVIEW_REQUEST,
        context={
            "order_id": order.order_id,
            "products": [item["name"] for item in order.items]
        },
        message_template="How was your experience with {products}?",
        scheduled_for=order.actual_delivery + timedelta(days=3)
    )
    await follow_up.create()
```

### Segment customers for campaign
```python
# Find customers for a reactivation campaign
dormant_customers = await Customer.find(
    Customer.last_purchase < datetime.utcnow() - timedelta(days=60),
    Customer.lifetime_value > 10000,
    Customer.churn_risk_score > 0.6
).to_list()

# Create campaign
campaign = Campaign(
    campaign_id=f"REACT-{datetime.utcnow().strftime('%Y%m%d')}",
    name="Win Back VIP Customers",
    type=CampaignType.REACTIVATION,
    target_segments=["dormant_vip"],
    message_template="We miss you {name}! Here's 25% off to welcome you back 💝",
    enable_ai_personalization=True
)
await campaign.create()
```

## Integration with Mem0 (Vector Storage)

The Customer schema includes `mem0_user_id` which links to the Mem0 memory system storing conversation embeddings in Qdrant. This enables:

1. **Infinite Memory**: All conversations are embedded and searchable
2. **Context Retrieval**: Past interactions inform current conversations
3. **Preference Learning**: Automatic extraction of style preferences
4. **Behavioral Insights**: Pattern recognition from conversation history

```python
# Example integration
async def get_customer_with_memories(phone_number: str):
    customer = await Customer.find_one(Customer.phone_number == phone_number)
    if customer and customer.mem0_user_id:
        # Fetch memories from Mem0/Qdrant
        memories = await mem0_client.get_memories(
            user_id=customer.mem0_user_id,
            limit=10
        )
        customer.memory_summary = summarize_memories(memories)
    return customer
```

## Performance Considerations

1. **Indexes**: All schemas include optimized indexes for common queries
2. **Pagination**: Use `.skip()` and `.limit()` for large datasets
3. **Aggregation**: Use MongoDB aggregation pipeline for complex analytics
4. **Caching**: Consider Redis for frequently accessed customer profiles
5. **Archival**: Move old interaction logs to cold storage after 6 months

## Security & Privacy

1. **PII Protection**: Phone numbers and emails are indexed but should be encrypted at rest
2. **Access Control**: Implement role-based access for different operations
3. **Audit Trail**: All modifications should be logged in InteractionLog
4. **Data Retention**: Follow local regulations for data retention periods
5. **Consent Management**: Track opt-in/opt-out in communication_preferences

This schema design provides a comprehensive foundation for building an AI-powered personal shopping assistant with advanced CRM capabilities, behavioral analytics, and hyper-personalization features.