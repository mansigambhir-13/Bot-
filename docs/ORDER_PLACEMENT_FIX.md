# Order Placement Fix Guide

## Problem
The `place_order` tool was being called with missing required parameters (`items` and `contact_info`) because the LLM was not using session data properly.

## Solution Implemented

### 1. Updated Prompt Instructions
- Added **CRITICAL ORDER RULE** to always use session data
- Emphasized that `place_order` must use `session.browsing_state.selected_item`
- Added clear parameter mapping from session to tool arguments

### 2. Enhanced place_order Documentation
- Added warnings against using hardcoded values
- Provided explicit mapping for each parameter:
  - `items` → from `session.browsing_state.selected_item`
  - `contact_info` → from `session.user_details` or defaults
  - `size` → extracted from user's message
  - `delivery_address` → from user's message

### 3. Added Order Flow Instructions
- Check session for selected item before placing order
- If no item selected, ask user to select first
- Extract size/address from user's current message
- Use defaults for missing contact information

### 4. Size Mapping Guide
```
"small"/"small size"/"s" → "S"
"medium"/"med"/"m" → "M"  
"large"/"big"/"l" → "L"
"extra large"/"xl" → "XL"
```

## Example Correct Flow

**User says**: "yes small size and address is delhi"

**Bot should**:
1. Check `session.browsing_state.selected_item` exists
2. Extract: size="S" (from "small size"), address="delhi"
3. Build place_order with:
```json
{
  "phone_number": "+918810757656",  // from session
  "items": [{
    "sku": "TSH001",  // from session.browsing_state.selected_item.sku
    "name": "Classic Cotton T-Shirt",  // from session.browsing_state.selected_item.name
    "quantity": 1,
    "size": "S",  // extracted from user message
    "color": "Default",  // default
    "price": 29.99  // from session.browsing_state.selected_item.price
  }],
  "delivery_address": "delhi",  // from user message
  "contact_info": {
    "name": "Customer",  // default
    "phone": "+918810757656",  // from session
    "email": "customer@example.com"  // default
  }
}
```

## Testing
Run the test script:
```bash
python test_order_placement_fix.py
```

## Key Changes in Prompt
1. Rule #8 added for critical order placement
2. Enhanced `place_order` tool documentation with session data requirements
3. Added detailed order flow example with actual session data usage
4. Added size mapping instructions
5. Clear warnings against using example/hardcoded values