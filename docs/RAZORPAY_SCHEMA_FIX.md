# Razorpay Schema Error Fix

## Problem
The Razorpay MCP server provides some tools with invalid schemas that cause OpenAI API errors:
```
Invalid schema for function 'fetch_all_instant_settlements': 
In context=('properties', 'expand'), array schema missing items.
```

## Solution Implemented

### 1. Tool Filtering
Added a blacklist of problematic Razorpay tools in `clothing_mcp_client.py`:
- `fetch_all_instant_settlements`
- `fetch_instant_settlement_with_id`
- `create_instant_settlement`
- `fetch_settlement_recon_details`

These tools are automatically skipped when loading available tools.

### 2. Schema Validation & Fixing
Added `_fix_schema_issues()` method that:
- Validates tool schemas before sending to OpenAI
- Fixes missing `items` field in array properties
- Ensures all required schema fields are present
- Provides safe defaults for invalid schemas

### 3. Optional Razorpay Disable
Added environment variable to temporarily disable Razorpay:
```bash
DISABLE_RAZORPAY_MCP=true
```

## Testing

Run the test script to verify the fix:
```bash
python test_razorpay_fix.py
```

## Available Razorpay Tools
The following tools remain available and working:
- `create_payment_link` - Create payment links
- `create_payment_link_upi` - Create UPI payment links
- `fetch_payment` - Get payment details
- `fetch_payment_link` - Get payment link status
- `update_payment` - Update payment notes
- `capture_payment` - Capture authorized payments
- `create_refund` - Process refunds
- `fetch_refund` - Get refund details
- `create_order` - Create Razorpay orders
- `fetch_order` - Get order details

## Quick Fix
If you still encounter issues, you can:

1. **Temporarily disable Razorpay:**
   ```bash
   export DISABLE_RAZORPAY_MCP=true
   ```

2. **Run without Razorpay tools:**
   The bot will still work with all clothing features, just without payment integration.

## Long-term Solution
The Razorpay MCP server (Go implementation) needs to be updated to provide valid OpenAI-compatible schemas. Specifically, array properties must include an `items` field defining the array element type.