# Database Schema Documentation

This document outlines the complete database schema for the AI Personal Shopper system with two main collections: `users` for basic data and `customer_profiles` for personalized analytics.

## Table 1: `users` (Basic User Data)

This table stores essential user information for authentication and basic operations.

| Field Name | Type | Required | Description | Example |
|------------|------|----------|-------------|---------|
| **phone_number** | String | Yes (Primary Key) | WhatsApp phone number with country code | "+919876543210" |
| **name** | String | No | User's name extracted from conversation | "Priya Sharma" |
| **email** | String | No | Email address | "priya.sharma@example.com" |
| **personal_info** | Object | Yes | Additional personal details | See structure below |
| **addresses** | Array[Object] | Yes | Delivery addresses | See structure below |
| **is_active** | Boolean | Yes | Whether user is active | true |
| **whatsapp_opt_in** | Boolean | Yes | WhatsApp communication consent | true |
| **created_at** | DateTime | Yes | First interaction timestamp | "2024-01-01T10:30:00Z" |
| **last_active** | DateTime | Yes | Last activity timestamp | "2024-08-14T15:45:00Z" |
| **first_purchase_date** | DateTime | No | Date of first purchase | "2024-01-15T14:20:00Z" |
| **total_orders** | Integer | Yes | Count of all orders | 12 |
| **total_spent** | Float | Yes | Total amount spent | 45000.00 |
| **mem0_user_id** | String | Yes | Link to Mem0 memories | "+919876543210" |
| **has_profile** | Boolean | Yes | Whether CustomerProfile exists | true |

**Indexes**: 
- `phone_number` (unique)
- `email`
- `last_active` (descending)
- `created_at`

### Nested Object Structures for Users Table:

#### personal_info
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| full_name | String | Complete name | "Priya Sharma" |
| age_group | String | Age range | "25-35" |
| occupation | String | Profession | "Software Engineer" |
| location | String | City/Region | "Bangalore" |
| gender | String | Gender identity | "female" |

#### addresses[]
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| type | String | Address type | "home" or "office" |
| line1 | String | Primary address line | "45 MG Road" |
| line2 | String | Secondary address line | "Near City Mall" |
| city | String | City name | "Bangalore" |
| state | String | State/Province | "Karnataka" |
| pincode | String | Postal code | "560001" |
| country | String | Country | "India" |
| is_default | Boolean | Default address flag | true |

---

## Table 2: `customer_profiles` (Personalized & Analytical Data)

This table stores all personalized data, AI insights, and behavioral analytics extracted from Mem0.

| Field Name | Type | Required | Description | Example |
|------------|------|----------|-------------|---------|
| **phone_number** | String | Yes (Primary Key) | Links to users table | "+919876543210" |
| **style_preferences** | Object | Yes | Fashion preferences | See structure below |
| **buying_patterns** | Object | Yes | Shopping behavior | See structure below |
| **ai_insights** | Object | Yes | AI-generated insights | See structure below |
| **segments** | Array[String] | Yes | Customer segments | ["repeat_buyer", "vip", "ethnic_lover"] |
| **communication_preferences** | Object | Yes | Contact preferences | See structure below |
| **behavioral_summary** | Object | Yes | Behavior analytics | See structure below |
| **interaction_metrics** | Object | Yes | Engagement metrics | See structure below |
| **mem0_sync_info** | Object | Yes | Sync metadata | See structure below |
| **profile_created_at** | DateTime | Yes | Profile creation date | "2024-01-01T10:35:00Z" |
| **profile_updated_at** | DateTime | Yes | Last update timestamp | "2024-08-14T15:45:00Z" |
| **last_interaction** | DateTime | Yes | Last chat timestamp | "2024-08-14T15:40:00Z" |

**Indexes**: 
- `phone_number` (unique)
- `segments`
- `ai_insights.churn_risk` (descending)
- `ai_insights.predicted_lifetime_value` (descending)
- `last_interaction` (descending)

### Nested Object Structures:

#### style_preferences
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| favorite_colors | Array[String] | Preferred colors | ["blue", "white", "pink"] |
| preferred_sizes | Object | Size chart | {tops: "M", dresses: "S", bottoms: "28"} |
| preferred_fits | Array[String] | Fit preferences | ["slim", "regular"] |
| preferred_brands | Array[String] | Brand preferences | ["Zara", "H&M"] |
| material_preferences | Array[String] | Fabric preferences | ["cotton", "linen"] |
| style_types | Array[String] | Style categories | ["casual", "ethnic", "formal"] |
| occasions | Array[String] | Shopping occasions | ["office", "party", "daily wear"] |

#### buying_patterns
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| budget_range | Object | Price range | {min: 1000, max: 5000, sweet_spot: 2500} |
| purchase_frequency | String | How often they buy | "monthly" |
| avg_order_value | Float | Average order amount | 3500 |
| preferred_shopping_time | String | When they shop | "evenings after 7 PM" |
| decision_speed | String | Purchase decision time | "24-48 hours" |
| price_sensitivity | String | Price consciousness | "medium" (high/medium/low) |
| discount_affinity | String | Response to discounts | "high" (high/medium/low) |
| payment_preference | String | Payment method | "online" or "cod" |

#### ai_insights
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| persona | String | AI-assigned persona | "Smart_Shopper" |
| personality_traits | Object | Trait scores (0-1) | See below |
| predicted_lifetime_value | Float | LTV prediction | 250000 |
| churn_risk | Float | Risk score (0-1) | 0.2 |
| next_purchase_probability | Float | Purchase likelihood (0-1) | 0.8 |
| upsell_potential | String | Upsell opportunity | "high" (high/medium/low) |

**personality_traits structure:**
- price_conscious: 0.7
- brand_loyal: 0.4
- trend_follower: 0.6
- quality_focused: 0.8
- impulse_buyer: 0.3

#### communication_preferences
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| preferred_language | String | Language code | "en" (en/hi/regional) |
| message_style | String | Communication style | "emoji_friendly" |
| preferred_contact_time | String | Best time to contact | "7PM-9PM" |
| message_frequency | String | How often to contact | "weekly" |
| channel_preference | String | Preferred channel | "whatsapp" |
| quiet_hours | Object | Do not disturb times | {start: "22:00", end: "09:00"} |

#### behavioral_summary
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| avg_response_time | String | Response speed | "5 minutes" |
| engagement_level | String | Engagement level | "high" (high/medium/low) |
| question_frequency | String | How often asks questions | "moderate" |
| product_exploration | String | Browsing behavior | "thorough" |
| return_rate | Float | Return percentage (0-1) | 0.05 |

#### interaction_metrics
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| total_conversations | Integer | Total chat sessions | 45 |
| avg_messages_per_session | Float | Messages per chat | 12.5 |
| products_viewed | Integer | Products looked at | 156 |
| products_tried_on | Integer | Virtual try-ons | 23 |
| cart_abandonment_rate | Float | Cart abandon rate (0-1) | 0.3 |
| conversion_rate | Float | Purchase rate (0-1) | 0.25 |

#### mem0_sync_info
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| total_memories | Integer | Memories in Mem0 | 127 |
| last_sync | DateTime | Last sync timestamp | "2024-08-14T15:45:00Z" |
| sync_version | Integer | Sync version number | 3 |
| facts_extracted | Integer | Facts extracted | 45 |
| confidence_score | Float | Data confidence (0-1) | 0.85 |

## Segment Values

Common segment values that can appear in the `segments` array:

- **Value-based**: "vip", "high_value", "regular", "new"
- **Behavior-based**: "frequent_buyer", "occasional_buyer", "dormant"
- **Preference-based**: "budget_shopper", "premium_buyer", "brand_loyalist"
- **Style-based**: "ethnic_lover", "western_wear", "formal_dresser"
- **Risk-based**: "at_risk", "loyal", "champion"
- **Channel-based**: "mobile_first", "whatsapp_only"
- **Time-based**: "weekend_shopper", "evening_shopper", "festive_buyer"

## AI Persona Types

Possible values for `ai_insights.persona`:

1. **Smart_Shopper** - Research-driven, value-conscious
2. **Premium_Buyer** - Quality-focused, brand-conscious
3. **Bargain_Hunter** - Discount-driven, price-sensitive
4. **Trend_Follower** - Fashion-forward, early adopter
5. **Practical_Buyer** - Functionality-focused, long-term thinking
6. **Impulse_Buyer** - Quick decisions, emotion-driven
7. **Sustainable_Shopper** - Eco-conscious, ethical buyer

## Usage Notes

1. **Primary Keys**: Both tables use `phone_number` as the primary identifier
2. **Relationships**: Tables are linked via `phone_number` field
3. **Data Flow**: Basic data → `users` table, Personalized data → `customer_profiles` table
4. **Sync Strategy**: Real-time updates after each conversation, batch sync every 30 minutes
5. **Privacy**: All personal data should be encrypted at rest and in transit

## Query Examples

### Find VIP customers in Bangalore:
```
customer_profiles.find({
    segments: "vip",
    personal_info.location: "Bangalore"
})
```

### Find customers at risk of churning:
```
customer_profiles.find({
    ai_insights.churn_risk: { $gt: 0.7 }
})
```

### Find evening shoppers who prefer ethnic wear:
```
customer_profiles.find({
    segments: { $all: ["evening_shopper", "ethnic_lover"] }
})
```