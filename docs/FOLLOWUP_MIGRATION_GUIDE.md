# Follow-up System Migration Guide

## Overview

This guide documents the migration of the follow-up system from the Onestep database to Core_db, including the consolidation of user data from Client_db.

## Migration Summary

### What Was Migrated

1. **Follow-up Events Collection**
   - Created `followup_events` collection in Core_db
   - Established all necessary indexes for performance
   - Ready for tracking cart abandonment and order review events

2. **User Data Migration**
   - `Client_db.users` → `Core_db.customers`
   - Renamed collection to better reflect its purpose
   - All 5 users successfully migrated with data integrity preserved

3. **Customer Profiles Migration**
   - `Client_db.customer_profiles` → `Core_db.customer_profiles`
   - All customer preference and analytics data migrated
   - Maintained all nested structures (style preferences, buying patterns, AI insights)

### Database Structure

#### Core_db Collections

```javascript
// followup_events - Tracks follow-up messaging events
{
  event_id: String (unique),
  user_phone: String,
  event_type: String, // "cart_item_added" or "order_placed"
  event_data: Object,
  event_timestamp: DateTime,
  followup_config: Object,
  status: String, // "active", "completed", "cancelled"
  messages_sent: Array,
  next_message_due: DateTime,
  completed_at: DateTime,
  completion_reason: String,
  created_at: DateTime,
  last_updated: DateTime
}

// customers - User information (migrated from Client_db.users)
{
  phone_number: String (unique),
  email: String,
  name: String,
  personal_info: {
    age_group: String,
    gender: String,
    occupation: String,
    location: String
  },
  is_active: Boolean,
  whatsapp_opt_in: Boolean,
  last_active: DateTime,
  created_at: DateTime
}

// customer_profiles - Customer analytics and preferences
{
  phone_number: String (unique),
  user_name: String,
  segments: Array,
  loyalty_score: Number,
  average_order_value: Number,
  total_orders: Number,
  total_spent: Number,
  style_preferences: Object,
  buying_patterns: Object,
  ai_insights: Object,
  created_at: DateTime,
  updated_at: DateTime
}
```

### Indexes Created

#### followup_events Indexes:
- `event_id` (unique)
- `user_phone`
- `event_type`
- `status`
- `next_message_due`
- `user_phone + event_type` (compound)
- `status + next_message_due` (compound)
- `created_at` (descending)
- `user_phone + status` (compound)

#### customers Indexes:
- `phone_number` (unique)
- `email`
- `whatsapp_opt_in`
- `created_at` (descending)

#### customer_profiles Indexes:
- `phone_number` (unique)
- `user_name`
- `segments`
- `loyalty_score` (descending)
- `created_at` (descending)

## Configuration Changes

### Environment Variables

Update your `.env` file:

```bash
# Change from:
DB_NAME=Onestep

# To:
DB_NAME=Core_db
```

### Code Updates

The following files have been updated to use Core_db:

1. `src/services/followup_service.py`
2. `scripts/monitor_followup_system.py`
3. `scripts/setup_followup_collections.py`

## Migration Scripts

### 1. Run Migration Script

```bash
python scripts/migrate_followup_to_core_db.py
```

This script:
- Creates followup_events collection with indexes
- Migrates users to customers collection
- Migrates customer_profiles
- Verifies data integrity

### 2. Verify Migration

```bash
python scripts/verify_core_db_migration.py
```

This script checks:
- All users were migrated correctly
- All customer profiles were migrated
- Follow-up collection is properly configured
- Data integrity is maintained

### 3. Update Configuration

```bash
python scripts/update_followup_configuration.py
```

This script:
- Updates your .env file
- Creates backups of original configuration
- Displays migration summary

## Testing the Migration

### 1. Test Follow-up Event Creation

```python
from src.services.followup_service import FollowUpService

# Initialize service
service = FollowUpService()
await service.connect()

# Create test cart event
event = await service.create_cart_event(
    user_phone="+919876543210",
    product={"name": "Test Product", "price": 999},
    cart_data={"cart_item_id": "test123"}
)
```

### 2. Monitor System Health

```bash
python scripts/monitor_followup_system.py
```

## Rollback Plan

If you need to rollback to the original configuration:

1. Restore `.env` from backup:
   ```bash
   cp .env.backup .env
   ```

2. Update code files to use "Onestep" instead of "Core_db"

3. Original data in Client_db remains unchanged

## Benefits of Migration

1. **Centralized Data**: All customer and follow-up data in one database
2. **Better Performance**: Optimized indexes for follow-up queries
3. **Cleaner Architecture**: Renamed collections for clarity (users → customers)
4. **Improved Maintainability**: Single database to manage

## Important Notes

- Phone number is the primary identifier across all collections
- All migrated documents include migration metadata
- Original data in Client_db is preserved
- The system maintains backward compatibility

## Support

For issues or questions about the migration:
1. Check migration logs in `scripts/` directory
2. Run verification script to diagnose issues
3. Review this documentation for configuration details