#!/usr/bin/env python3
"""
Direct test of beauty products database functionality
"""

import asyncio
import os
import sys
from dotenv import load_dotenv
import asyncpg

# Load environment variables
load_dotenv()

async def test_beauty_database():
    """Test the beauty products database directly"""
    
    try:
        # Get database URL
        db_url = os.getenv("DEMO_DATABASE_URL")
        if not db_url:
            print("Error: DEMO_DATABASE_URL environment variable is required")
            return False
        
        print("Testing beauty products database...")
        print(f"Database URL: {db_url[:30]}...")
        
        # Test database connection
        connection = await asyncpg.connect(db_url)
        
        # Test 1: Count total products
        print("\n1. Testing total product count:")
        count = await connection.fetchval("SELECT COUNT(*) FROM public.beauty_products WHERE is_active = true")
        print(f"Total active products: {count}")
        
        # Test 2: Get all products (basic)
        print("\n2. Testing get all products:")
        query = """
            SELECT sku, product_name, brand, price, category, created_at
            FROM public.beauty_products 
            WHERE is_active = true
            ORDER BY created_at DESC 
            LIMIT 10
        """
        rows = await connection.fetch(query)
        print(f"Products found: {len(rows)}")
        for row in rows:
            created_at = row['created_at'].isoformat() if row['created_at'] else 'Unknown'
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']}) [{row['category']}]")
        
        # Test 3: Get products by category (foundation)
        print("\n3. Testing category filter (foundation):")
        query = """
            SELECT sku, product_name, brand, price, category 
            FROM public.beauty_products 
            WHERE is_active = true AND category ILIKE $1
            ORDER BY created_at DESC 
            LIMIT 5
        """
        rows = await connection.fetch(query, "%foundation%")
        print(f"Foundation products found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']})")
        
        # Test 4: Get products by brand (Lakme)
        print("\n4. Testing brand filter (Lakme):")
        query = """
            SELECT sku, product_name, brand, price, category 
            FROM public.beauty_products 
            WHERE is_active = true AND brand ILIKE $1
            ORDER BY created_at DESC 
            LIMIT 5
        """
        rows = await connection.fetch(query, "%lakme%")
        print(f"Lakme products found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']})")
        
        # Test 5: Get products by price range
        print("\n5. Testing price filter (max ₹500):")
        query = """
            SELECT sku, product_name, brand, price, category 
            FROM public.beauty_products 
            WHERE is_active = true AND price <= $1
            ORDER BY price ASC 
            LIMIT 5
        """
        rows = await connection.fetch(query, 500.0)
        print(f"Products under ₹500 found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']})")
        
        # Test 6: Get products by skin tone (fair)
        print("\n6. Testing skin tone filter (fair):")
        query = """
            SELECT sku, product_name, brand, price, skin_tones 
            FROM public.beauty_products 
            WHERE is_active = true AND $1 = ANY(skin_tones)
            ORDER BY created_at DESC 
            LIMIT 5
        """
        rows = await connection.fetch(query, "fair")
        print(f"Products for fair skin found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']}")
            print(f"    Skin tones: {list(row['skin_tones']) if row['skin_tones'] else 'None'}")
        
        # Test 7: Complex filter (foundation under ₹1000)
        print("\n7. Testing complex filter (foundation under ₹1000):")
        query = """
            SELECT sku, product_name, brand, price, category 
            FROM public.beauty_products 
            WHERE is_active = true 
            AND category ILIKE $1 
            AND price <= $2
            ORDER BY price ASC 
            LIMIT 5
        """
        rows = await connection.fetch(query, "%foundation%", 1000.0)
        print(f"Affordable foundation products found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']})")
        
        # Test 8: Get product details with arrays
        print("\n8. Testing full product details:")
        query = """
            SELECT sku, product_name, brand, price, category, 
                   skin_tones, undertones, key_features, best_for
            FROM public.beauty_products 
            WHERE is_active = true 
            ORDER BY created_at DESC 
            LIMIT 3
        """
        rows = await connection.fetch(query)
        print(f"Detailed products found: {len(rows)}")
        for row in rows:
            print(f"\n  Product: {row['product_name']} ({row['sku']})")
            print(f"  Brand: {row['brand']} | Price: ₹{row['price']} | Category: {row['category']}")
            print(f"  Skin Tones: {list(row['skin_tones']) if row['skin_tones'] else 'Not specified'}")
            print(f"  Undertones: {list(row['undertones']) if row['undertones'] else 'Not specified'}")
            print(f"  Key Features: {list(row['key_features']) if row['key_features'] else 'Not specified'}")
            print(f"  Best For: {list(row['best_for']) if row['best_for'] else 'Not specified'}")
        
        await connection.close()
        print("\n✓ All database tests completed successfully!")
        print("\nThe get_beauty_product tool should work with these database queries.")
        return True
        
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Testing beauty products database functionality...")
    success = asyncio.run(test_beauty_database())
    
    if success:
        print("\n✓ Beauty products database test passed!")
        print("The get_beauty_product MCP tool is ready to use!")
    else:
        print("\n✗ Beauty products database test failed!")
        sys.exit(1)