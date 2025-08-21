# Session Defaults Implementation Guide

## Overview
As requested, the system now uses hardcoded default values for user name and address, reducing the information needed from users during order placement.

## Implementation Details

### 1. Session Manager Updates
File: `/src/core/session_manager.py`

The `_create_new_session` method now includes hardcoded defaults:
```python
"user_details": {
    "name": "Yathrath",  # Hardcoded for now
    "id": None,
    "address": "Delhi"   # Hardcoded for now
},
"order_state": {
    "delivery_address": "Delhi",  # Hardcoded for now
    "contact_info": {
        "name": "Yathrath",      # Hardcoded for now
        "phone": phone_number,    # From session
        "address": "Delhi"        # Hardcoded for now
    }
}
```

### 2. Bot Prompt Updates
File: `/src/core/prompts/clothing_bot_prompt.md`

Updated the order flow instructions to:
- Use session defaults for name and address
- Only ask user for size preference
- Clearly indicate which fields come from session vs user input

Key changes:
```
Already in session:
- mobile_no: {session.phone_number} ✓
- name: "Yathrath" (session.user_details.name) ✓
- address: "Delhi" (session.user_details.address) ✓
- product_sku: {session.browsing_state.selected_item.sku} ✓
- product_details: {session.browsing_state.selected_item.name} ✓
- quantity: 1 (hardcoded) ✓

Only need from user:
- Size preference (if they want to specify)
```

### 3. Order API Integration
File: `/src/mcp/clothing_tryon_server.py`

The `place_order` tool now uses the hardcoded values:
```python
api_payload = {
    "mobile_no": phone_number,
    "name": "Yathrath",  # Hardcoded as requested
    "address": "Delhi",  # Hardcoded as requested
    "product_sku": first_item['sku'],
    "product_details": first_item['name'],
    "quantity": 1  # Hardcoded as requested
}
```

## User Experience Flow

### Before (Multiple Questions):
1. Bot: "What's your name?"
2. User: "John"
3. Bot: "What's your delivery address?"
4. User: "Mumbai"
5. Bot: "What size?"
6. User: "Medium"
7. Bot: "Creating order..."

### After (Single Question):
1. Bot: "What size would you like?"
2. User: "Medium"
3. Bot: "Perfect! Creating your order..."

Or even simpler if user provides size upfront:
1. User: "I want to order this in small size"
2. Bot: "Perfect! Creating your order for [item] (Size S)..."

## Testing

Run the test script to verify the implementation:
```bash
python test_session_defaults.py
```

This will:
1. Create a new session and verify defaults are set
2. Test the complete order flow with minimal user input
3. Confirm only size is requested from user

## Important Notes

1. **Temporary Solution**: These hardcoded values are marked "for now" and should be replaced with proper user management in production

2. **API Requirements**: The external order API expects these exact field names:
   - `mobile_no` (not `phone_number`)
   - `name`
   - `address`
   - `product_sku`
   - `product_details`
   - `quantity`

3. **Session Persistence**: The defaults are stored in Redis sessions with 24-hour TTL

4. **Future Enhancement**: When ready to remove hardcoded values:
   - Update `_create_new_session` to set name/address as None
   - Update bot prompt to ask for missing information
   - Consider adding user profile management

## Verification Checklist

- [x] Session manager creates sessions with hardcoded defaults
- [x] Bot prompt uses session data first, asks user second
- [x] Order placement API receives correct hardcoded values
- [x] User only needs to provide size preference
- [x] Payment flow continues after order placement