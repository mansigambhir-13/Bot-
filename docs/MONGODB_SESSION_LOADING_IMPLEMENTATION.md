# MongoDB Session Loading Implementation

## Overview

Implemented automatic MongoDB data loading when new sessions are created, ensuring users don't start with empty profiles when they have existing data in the database.

## Implementation Details

### 1. Modified SessionManager (`src/core/session_manager.py`)

#### Changed Line 43:
```python
# Old:
session = self._create_new_session(phone_number)

# New:
session = await self._create_session_with_db_data(phone_number)
```

#### Added New Method:
```python
async def _create_session_with_db_data(self, phone_number: str) -> Dict[str, Any]:
    """Create new session with data loaded from MongoDB"""
    # Creates base session structure
    # Loads user and customer profile from MongoDB
    # Maps MongoDB data to session fields
    # Updates legacy fields for compatibility
    # Marks session with db_data_loaded flag
```

### 2. Created MongoDB Data Loader (`src/services/mongodb_data_loader.py`)

Service that:
- Loads data from `users` and `customer_profiles` collections
- Formats MongoDB documents for session structure
- Handles missing data gracefully
- Initializes Beanie ODM connection

Key methods:
- `load_user_data()` - Loads from users collection
- `load_customer_profile()` - Loads from customer_profiles
- `format_for_session()` - Converts MongoDB data to session format

### 3. Created Schema Mapping (`src/core/schema_mapping.py`)

Defines mappings between:
- MongoDB fields → Session fields
- Mem0 extractions → MongoDB fields
- Session fields → MongoDB fields (for reference)

Example mappings:
```python
"users.name" → "user_data.user_info.name"
"customer_profiles.segments" → "user_data.user_segments"
"Customer name:" → "users.name" (Mem0 extraction)
```

### 4. Data Flow

```
New WhatsApp Message
        ↓
Session Manager checks Redis
        ↓
No session found
        ↓
_create_session_with_db_data()
        ↓
MongoDB Loader queries DB
        ↓
Format and map data
        ↓
Populate session structure
        ↓
Save to Redis (24h TTL)
```

## What Gets Loaded

From **users** collection:
- Name, email, location
- Personal info (age, gender, occupation)
- Purchase history (orders, spending)
- Addresses
- Activity timestamps

From **customer_profiles** collection:
- Customer segments
- Loyalty score and tier
- Style preferences (colors, brands, sizes)
- Buying patterns (budget, frequency)
- AI insights (price sensitivity, decision style)
- Communication preferences

## Session Structure After Loading

```javascript
{
  // Loaded from MongoDB
  "user_data": {
    "user_info": {
      "name": "Priya Sharma",
      "email": "priya@example.com",
      "location": "Bangalore"
    },
    "user_segments": ["repeat_buyer", "premium"],
    "loyalty_metrics": {
      "score": 8.5,
      "tier": "gold"
    }
    // ... other loaded data
  },
  
  // Markers
  "db_data_loaded": true,
  "db_load_timestamp": "2024-01-15T10:30:00Z",
  
  // Real-time conversation state
  "fashion": {
    "service_state": "initial",
    "cart_items": []
  }
}
```

## Testing

### Run Tests:
```bash
# Unit tests
python tests/test_mongodb_session_loading.py

# Integration test
python scripts/test_session_db_loading.py

# Monitor data flow
python scripts/monitor_data_flow.py
```

### Verify Implementation:
1. Ensure MongoDB has sample data:
   ```bash
   python scripts/setup_mongodb_collections.py --sample
   ```

2. Start a new conversation with existing user
3. Check session has DB data loaded
4. Verify user sees personalized experience

## Benefits

1. **Seamless Experience**: Users don't lose their preferences between sessions
2. **Instant Personalization**: Bot knows user preferences from first message
3. **Data Consistency**: Session reflects latest MongoDB data
4. **Efficient**: Only loads on session creation, not every message

## Important Notes

1. **One-way sync**: Session doesn't update MongoDB (Mem0 handles that)
2. **Graceful fallback**: If DB load fails, creates empty session
3. **Performance**: Async loading doesn't block conversation
4. **Compatibility**: Updates both new and legacy session fields