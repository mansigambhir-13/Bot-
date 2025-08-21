# Database Models Verification Report

## Summary
This document verifies the database models and setup for user and personalization storage in the clothing try-on bot system.

## Database Models Overview

### 1. User Model (`src/models/database.py`)
The `User` model is properly defined with all necessary fields for user management:

**Key Fields:**
- `phone_number`: Unique identifier for WhatsApp users
- `name`, `email`: Basic user information
- `preferences`: Dictionary for storing user preferences
- `is_active`, `whatsapp_opt_in`: User status flags
- `created_at`, `last_active`: Timestamps for tracking user activity
- `first_purchase_date`, `total_orders`, `total_spent`: Purchase history
- `mem0_user_id`: Integration with Mem0 memory system (defaults to phone number)
- `has_profile`: Boolean flag indicating if CustomerProfile exists

**Collection:** `cloths_collection_users`
**Indexes:** phone_number, email, last_active, created_at

### 2. UserMemoryProfile Model (`src/models/database.py`)
Stores Mem0 memory metadata for users:

**Key Fields:**
- `user_id`: Phone number as unique identifier
- `total_memories`: Count of stored memories
- `first_interaction`, `last_interaction`: Interaction timestamps
- `personalization_enabled`: Feature flag
- `extracted_preferences`: Dictionary of extracted user preferences
- `behavioral_summary`: AI-generated behavioral insights
- `interaction_count`: Total number of interactions

**Collection:** `user_memory_profiles`
**Indexes:** user_id, last_interaction

### 3. CustomerProfile Model (`src/models/customer_profile.py`)
Comprehensive customer profile with enriched personalization data:

**Key Sections:**
1. **Personal Information**
   - Full name, email, age, gender, location, city, profession

2. **Style Preferences**
   - Preferred colors, brands, sizes
   - Style types (casual, formal, ethnic)
   - Fabric and occasion preferences

3. **Buying Patterns**
   - Average order value, price range
   - Purchase frequency, seasonal patterns
   - Budget consciousness level

4. **Customer Segments**
   - VIP, frequent buyer, etc.

5. **Communication Preferences**
   - Language, message frequency
   - Preferred times, opt-in status

6. **AI-Generated Insights**
   - Personality traits, shopping motivations
   - Brand affinities, price sensitivity
   - Loyalty score, churn risk, lifetime value prediction

7. **Interaction Summary**
   - Conversation count, images shared
   - Common queries, favorite products, wishlist

8. **Try-On History**
   - Total try-ons, favorite items, conversion rate

9. **Feedback and Reviews**
   - Satisfaction score, NPS, reviews

10. **Mem0 Sync Metadata**
    - Last sync time, memory count, sync status

**Collection:** `customer_profiles`
**Indexes:** phone_number, segments, updated_at, loyalty_score, average_order_value

### 4. Additional Models
- **Clothes**: Product catalog
- **TryOnSession**: Virtual try-on sessions
- **Order**: Order management

## Database Initialization

The database is initialized in `init_db()` function which:
1. Connects to MongoDB using connection string from environment
2. Initializes Beanie ODM with all document models
3. Sets up all collections and indexes

**Usage in webhooks:**
```python
# From twilio_webhook.py startup_event()
deps.mongo_client = await init_db(mongo_uri, db_name)
```

## Integration Points

### 1. Mem0 Integration
- User model has `mem0_user_id` field
- UserMemoryProfile tracks Mem0 memory metadata
- CustomerProfile has `mem0_sync` section for sync tracking

### 2. Personalization Service
- Uses all three user-related models
- Processes conversations and stores in Mem0
- Syncs extracted data to MongoDB via `mem0_mongodb_sync` service

### 3. Session Management
- SessionManager uses Redis for active sessions
- Links to User model for persistent data

## Model Relationships

1. **User ↔ CustomerProfile**
   - CustomerProfile has a Link field to User
   - One-to-one relationship via phone_number

2. **User ↔ UserMemoryProfile**
   - Linked via user_id (phone_number)
   - One-to-one relationship

3. **User ↔ Orders/TryOnSessions**
   - One-to-many relationships via user_id

## Export Configuration

The models are properly exported in `src/models/__init__.py`:
```python
from .database import Clothes, User, TryOnSession, Order, UserMemoryProfile, init_db
from .customer_profile import CustomerProfile

__all__ = ["Clothes", "User", "TryOnSession", "Order", "UserMemoryProfile", "CustomerProfile", "init_db"]
```

## Verification Status

✅ **User Model**: Properly defined with all necessary fields for basic user management
✅ **UserMemoryProfile Model**: Set up for Mem0 integration and memory tracking
✅ **CustomerProfile Model**: Comprehensive profile with personalization data
✅ **Database Initialization**: Proper setup with Beanie ODM
✅ **Model Exports**: All models properly exported for use
✅ **Indexes**: Appropriate indexes for query performance
✅ **Relationships**: Proper linking between models

## Conclusion

The database models are properly set up for user and personalization storage. The system has:
- Basic user management (User model)
- Memory tracking for Mem0 integration (UserMemoryProfile)
- Comprehensive customer profiling (CustomerProfile)
- Proper initialization and export configuration

The architecture supports the full personalization flow from conversation processing through Mem0 to enriched customer profiles in MongoDB.