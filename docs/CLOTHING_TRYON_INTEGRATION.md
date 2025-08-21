# Clothing Try-On Bot Integration Guide

## Overview
This guide explains how the clothing try-on bot works with the MCP server to provide virtual try-on and order placement functionality.

## Database Setup

### Clothes Collection
The MongoDB `cloths_collection_clothes` contains 5 sample items:

1. **Classic Cotton T-Shirt** (TSH001) - $29.99
   - Image: `/cloths_image/14556_00.jpg`
   - Category: tshirt
   - Sizes: S, M, L, XL, XXL
   - Colors: Black, White, Navy Blue, Gray

2. **Formal Business Shirt** (SHT002) - $59.99
   - Image: `/cloths_image/14571_00.jpg`
   - Category: shirt
   - Sizes: S, M, L, XL, XXL
   - Colors: White, Light Blue, Pink

3. **Summer Floral Dress** (DRS003) - $79.99
   - Image: `/cloths_image/14572_00.jpg`
   - Category: dress
   - Sizes: XS, S, M, L, XL
   - Colors: Floral Print, Blue, Pink

4. **Denim Jacket** (JKT004) - $89.99
   - Image: `/cloths_image/14583_00.jpg`
   - Category: jacket
   - Sizes: S, M, L, XL, XXL
   - Colors: Blue Denim, Black Denim, Light Wash

5. **Elegant Blouse** (TOP005) - $49.99
   - Image: `/cloths_image/14586_00.jpg`
   - Category: top
   - Sizes: XS, S, M, L, XL
   - Colors: Cream, Black, Maroon, Navy

## MCP Server Tools

The MCP server (`src/mcp/clothing_tryon_server.py`) provides three tools:

### 1. **virtual_tryon**
Processes virtual try-on requests using user photos and product images.

**Parameters:**
- `user_phone`: User's phone number
- `user_image_url`: URL of user's photo
- `product_image_url`: URL of the product image
- `category`: Clothing category (tshirt, shirt, dress, etc.)
- `product_sku`: Optional product SKU

**Returns:**
- `generated_image_url`: URL of the try-on result
- `processing_time`: Time taken to process

### 2. **update_session**
Updates Redis session data for maintaining conversation state.

**Parameters:**
- `phone_number`: User's phone number
- `updates`: Dictionary of data to update in session

### 3. **place_order**
Creates an order in the MongoDB `cloths_collection_orders`.

**Parameters:**
- `phone_number`: User's phone number
- `items`: Array of items with SKU, name, quantity, size, color, price
- `delivery_address`: Delivery address
- `contact_info`: Contact details (name, phone, email)
- `notes`: Optional order notes

**Returns:**
- `order_id`: Unique order identifier
- `total_amount`: Total order value
- `status`: Order status

## User Flow

### 1. Browse Products
User asks: "Show me t-shirts" or "What jackets do you have?"
- Bot queries the clothes collection
- Returns matching products with details

### 2. Virtual Try-On
User: "I want to try on the denim jacket"
- Bot identifies the product (JKT004)
- Calls `virtual_tryon` tool with user image and product image
- Returns generated try-on image

### 3. Order Placement
User: "OK, I want to buy this!"
- Bot retrieves selected product from session
- Calls `place_order` tool with item details
- Creates order in database
- Returns order confirmation

## Testing

### Run Test Scripts:
```bash
# Populate database with sample clothes
python scripts/populate_clothes_simple.py

# Test complete flow (browse -> try-on -> order)
python scripts/test_tryon_order_flow.py

# Test MCP server connection
python src/mcp/fixed_mcp_client.py
```

### Sample User Queries:
1. "Show me all t-shirts"
2. "I want to see formal shirts"
3. "Show me dresses under $100"
4. "I want to try on the Classic Cotton T-Shirt"
5. "OK, I'll take it in size L and black color"

## Image Handling

### Local Images
Product images are stored in `/cloths_image/` directory:
- 14556_00.jpg - T-Shirt
- 14571_00.jpg - Formal Shirt
- 14572_00.jpg - Dress
- 14583_00.jpg - Denim Jacket
- 14586_00.jpg - Blouse

### Production Setup
In production, images should be:
1. Uploaded to S3 or similar storage
2. Served via CDN
3. URLs updated in database

## Environment Variables

Required in `.env`:
```
# MongoDB
MONGODB_URI=your_mongodb_uri
DB_NAME=Onestep

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Virtual Try-On (optional)
FAL_KEY=your_fal_api_key
```

## Error Handling

The system handles:
- Missing product images (uses placeholder)
- Try-on API failures (returns mock result)
- MongoDB connection issues (graceful degradation)
- Invalid user inputs (helpful error messages)

## Notes

1. The try-on service uses fal.ai CatVTON API when `FAL_KEY` is set
2. Without `FAL_KEY`, it returns a mock placeholder image
3. All tools return JSON responses for easy parsing
4. Session data expires after 1 hour (configurable)
5. Orders are stored with UUID for unique identification