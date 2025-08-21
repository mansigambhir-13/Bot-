# Data Flow Architecture

## Overview

This document describes the complete data flow in the AI Personal Shopper system, focusing on how user data flows between WhatsApp conversations, sessions, Mem0, and MongoDB.

## Data Flow Diagram

```
WhatsApp User
     |
     v
Twilio Webhook
     |
     v
Session Manager
     |
     +---> New Session? ---> MongoDB Loader
     |                           |
     |                           v
     |                      Load User & Profile
     |                           |
     |                           v
     |                      Populate Session
     |
     v
Conversation Processing
     |
     v
Mem0 Memory Extraction
     |
     v
Mem0 MongoDB Sync
     |
     v
MongoDB (Users & Customer Profiles)
```

## Detailed Flow

### 1. Session Creation (MongoDB → Session)

When a new user starts a conversation:

1. **Session Manager** checks Redis for existing session
2. If no session exists, calls `_create_session_with_db_data()`
3. **MongoDB Loader** queries:
   - `users` collection for basic info
   - `customer_profiles` collection for preferences
4. Data is formatted and loaded into session structure
5. Session is saved to Redis with 24-hour TTL

### 2. Conversation Processing (Session ↔ Mem0)

During conversation:

1. User messages are processed by conversational agent
2. Session data provides context for personalization
3. Mem0 extracts new facts from conversation
4. Extracted facts are stored in Mem0's memory system

### 3. Memory Synchronization (Mem0 → MongoDB)

Periodically or after conversations:

1. **Mem0 MongoDB Sync** service fetches memories from Mem0
2. **LLM Memory Parser** extracts structured data:
   - Personal information
   - Style preferences
   - Shopping behavior
   - Purchase patterns
3. Updates are written to MongoDB:
   - Basic info → `users` collection
   - Preferences → `customer_profiles` collection

## Key Components

### MongoDB Collections

#### Users Collection
```javascript
{
  phone_number: "+919876543210",
  name: "Priya Sharma",
  email: "priya@example.com",
  personal_info: {
    location: "Bangalore",
    age_group: "25-35",
    gender: "female",
    occupation: "Software Engineer"
  },
  addresses: [...],
  total_orders: 5,
  total_spent: 15000,
  last_active: "2024-01-15T10:30:00Z"
}
```

#### Customer Profiles Collection
```javascript
{
  phone_number: "+919876543210",
  segments: ["repeat_buyer", "premium"],
  loyalty_score: 8.5,
  style_preferences: {
    preferred_colors: ["blue", "green"],
    favorite_brands: ["Zara", "H&M"],
    preferred_sizes: {"tops": "M", "dresses": "L"}
  },
  buying_patterns: {
    average_order_value: 3000,
    preferred_price_range: {"min": 1000, "max": 5000},
    purchase_frequency: "monthly"
  },
  ai_insights: {
    price_sensitivity: "medium",
    decision_making_style: "researcher"
  }
}
```

### Session Structure

The session contains both MongoDB-loaded data and real-time conversation state:

```javascript
{
  user_data: {
    user_info: { /* From MongoDB */ },
    user_physical_profile: { /* From MongoDB */ },
    user_purchase_pattern: { /* From MongoDB */ },
    user_segments: [ /* From MongoDB */ ],
    // ... other user data
  },
  fashion: {
    // Real-time conversation state
    selected_product_data: {},
    service_state: "browsing",
    cart_items: []
  },
  db_data_loaded: true,
  db_load_timestamp: "2024-01-15T10:30:00Z"
}
```

### Mem0 Memories

Mem0 stores unstructured memories that get parsed:

```
"Customer name: Priya Sharma"
"Prefers blue and green colors"
"Budget preference: 1000-5000 rupees"
"Shopping frequency: monthly"
```

## Data Consistency

### Schema Alignment

The system maintains consistency through:

1. **Schema Mapper** - Maps fields between MongoDB, Session, and Mem0
2. **MongoDB Loader** - Formats DB data for session structure
3. **LLM Memory Parser** - Extracts structured data from Mem0 memories

### Update Flow

1. **No Session → MongoDB updates**: Sessions are temporary caches
2. **Mem0 is source of truth**: All new data comes from conversation extraction
3. **MongoDB is persistent storage**: Long-term user profiles

## Implementation Files

- `/src/core/session_manager.py` - Session creation with DB loading
- `/src/services/mongodb_data_loader.py` - MongoDB data loading service
- `/src/services/mem0_mongodb_sync.py` - Mem0 to MongoDB sync
- `/src/core/schema_mapping.py` - Schema mapping configuration
- `/src/core/mem0_custom_config.py` - Mem0 extraction prompts

## Best Practices

1. **Session Loading**: Always load DB data for new sessions
2. **Memory Extraction**: Let Mem0 handle all new data extraction
3. **Sync Frequency**: Run sync after each conversation or every 30 minutes
4. **Schema Evolution**: Update schema mapper when adding new fields
5. **Error Handling**: Gracefully handle missing DB data

## Testing

Run tests to verify data flow:

```bash
# Test MongoDB session loading
python tests/test_mongodb_session_loading.py

# Test Mem0 MongoDB sync
python tests/test_mem0_mongodb_sync.py

# Test schema alignment
python tests/test_schema_alignment.py
```