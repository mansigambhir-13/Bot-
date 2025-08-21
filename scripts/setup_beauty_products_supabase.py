#!/usr/bin/env python3
"""
Script to populate the beauty_products table with sample data.
This script connects to PostgreSQL using the same pattern as the message service.
"""

import os
import sys
import asyncio
import asyncpg
from dotenv import load_dotenv
from datetime import datetime, timezone

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Load environment variables
load_dotenv()

async def setup_beauty_products():
    """Setup beauty products table with sample data"""
    
    # Get database URL
    db_url = os.getenv("DEMO_DATABASE_URL")
    if not db_url:
        print("Error: DEMO_DATABASE_URL environment variable is required")
        return False
    
    print(f"Connecting to database...")
    
    try:
        # Connect to database
        connection = await asyncpg.connect(db_url)
        
        # Sample beauty products data
        sample_products = [
            {
                'sku': 'LAK-ABS-FOUND-01',
                'product_name': 'Lakme Absolute Matte Foundation',
                'brand': 'Lakme',
                'price': 950.00,
                'category': 'foundation',
                'link': 'https://www.lakmeindia.com/absolute-matte-foundation',
                'skin_tones': ['fair', 'medium', 'olive'],
                'undertones': ['warm', 'neutral'],
                'coverage': 'medium to full',
                'finish': 'matte',
                'shades': ['Natural Shell', 'Natural Marble', 'Natural Honey'],
                'skin_types': ['oily', 'combination'],
                'key_ingredients': ['polymers', 'silica'],
                'spf': 16,
                'key_features': ['long-lasting', 'oil-free', 'transfer-resistant'],
                'best_for': ['oily skin', 'humid climate', 'daily wear'],
                'where_to_buy': ['Nykaa', 'Amazon', 'Lakme stores'],
                'in_stock': True,
                'stock_quantity': 50
            },
            {
                'sku': 'MAY-FITME-FOUND-02',
                'product_name': 'Maybelline Fit Me Matte Foundation',
                'brand': 'Maybelline',
                'price': 499.00,
                'category': 'foundation',
                'link': 'https://www.maybelline.co.in/face/foundation/fit-me-matte-poreless-foundation',
                'skin_tones': ['fair', 'light', 'medium', 'tan', 'dark'],
                'undertones': ['warm', 'cool', 'neutral'],
                'coverage': 'medium',
                'finish': 'natural matte',
                'shades': ['102 Fair Ivory', '120 Classic Ivory', '128 Warm Nude', '220 Natural Beige', '310 Sun Beige'],
                'skin_types': ['all'],
                'key_ingredients': ['micro-powders', 'clay'],
                'spf': None,
                'key_features': ['lightweight', 'non-comedogenic', 'broad shade range', 'pore minimizing'],
                'best_for': ['all skin types', 'beginners', 'everyday use'],
                'where_to_buy': ['Nykaa', 'Amazon', 'local stores', 'Maybelline counters'],
                'in_stock': True,
                'stock_quantity': 75
            },
            {
                'sku': 'SUG-BOG-FOUND-03',
                'product_name': 'Sugar Cosmetics Base of Glory Foundation',
                'brand': 'Sugar Cosmetics',
                'price': 1299.00,
                'category': 'foundation',
                'link': 'https://www.sugarcosmetics.com/base-of-glory-buildable-coverage-foundation',
                'skin_tones': ['fair', 'light', 'medium', 'olive', 'tan', 'dark'],
                'undertones': ['warm', 'cool', 'neutral'],
                'coverage': 'full',
                'finish': 'radiant matte',
                'shades': ['10 Porcelain', '20 Ivory', '30 Sand', '40 Honey', '50 Caramel', '60 Espresso'],
                'skin_types': ['all'],
                'key_ingredients': ['hyaluronic acid', 'vitamin E'],
                'spf': None,
                'key_features': ['buildable', 'long-wearing', 'transfer-resistant', 'cruelty-free'],
                'best_for': ['special occasions', 'photography', 'long events'],
                'where_to_buy': ['Nykaa', 'Sugar stores', 'Amazon', 'Sugar website'],
                'in_stock': True,
                'stock_quantity': 30
            },
            {
                'sku': 'SUG-MAH-LIP-04',
                'product_name': 'Sugar Cosmetics Matte As Hell Lipstick',
                'brand': 'Sugar Cosmetics',
                'price': 799.00,
                'category': 'lipstick',
                'link': 'https://www.sugarcosmetics.com/matte-as-hell-crayon-lipstick',
                'skin_tones': ['all'],
                'undertones': ['warm', 'cool'],
                'coverage': 'full',
                'finish': 'matte',
                'shades': ['01 Scarlett OHara', '02 Raging Bull', '03 Gwen Stefani', '04 Viola Davis'],
                'skin_types': ['all'],
                'key_ingredients': ['vitamin E', 'jojoba oil'],
                'spf': None,
                'key_features': ['highly pigmented', 'transfer-proof', 'long-lasting', 'comfortable'],
                'best_for': ['bold looks', 'special events', 'statement lips'],
                'where_to_buy': ['Nykaa', 'Sugar stores', 'Amazon'],
                'in_stock': True,
                'stock_quantity': 60
            },
            {
                'sku': 'LAK-ENR-LIP-05',
                'product_name': 'Lakme Enrich Matte Lipstick',
                'brand': 'Lakme',
                'price': 450.00,
                'category': 'lipstick',
                'link': 'https://www.lakmeindia.com/enrich-matte-lipstick',
                'skin_tones': ['fair', 'light', 'medium', 'olive'],
                'undertones': ['warm', 'neutral'],
                'coverage': 'medium to full',
                'finish': 'matte',
                'shades': ['M403 Rose Affair', 'M404 Red Velvet', 'M405 Mauve Magic', 'M406 Berry Base'],
                'skin_types': ['all'],
                'key_ingredients': ['vitamin E', 'moisturizing agents'],
                'spf': None,
                'key_features': ['moisturizing', 'comfortable wear', 'Indian skin tested', 'affordable'],
                'best_for': ['daily wear', 'office looks', 'budget-friendly'],
                'where_to_buy': ['Nykaa', 'Amazon', 'Lakme counters', 'local stores'],
                'in_stock': True,
                'stock_quantity': 80
            },
            {
                'sku': 'SUG-BTR-EYE-06',
                'product_name': 'Sugar Cosmetics Blend The Rules Eyeshadow Palette',
                'brand': 'Sugar Cosmetics',
                'price': 1599.00,
                'category': 'eyeshadow',
                'link': 'https://www.sugarcosmetics.com/blend-the-rules-eyeshadow-palette',
                'skin_tones': ['all'],
                'undertones': ['warm'],
                'coverage': 'buildable',
                'finish': 'matte, shimmer, metallic',
                'shades': ['9 shades including neutral browns, warm golds, deep berries'],
                'skin_types': ['all'],
                'key_ingredients': ['talc-free formula', 'vitamin E'],
                'spf': None,
                'key_features': ['highly pigmented', 'blendable', 'long-lasting', 'versatile'],
                'best_for': ['versatile looks', 'day to night', 'travel'],
                'where_to_buy': ['Nykaa', 'Sugar stores', 'Amazon'],
                'in_stock': True,
                'stock_quantity': 25
            },
            {
                'sku': 'HIM-NEEM-SKIN-07',
                'product_name': 'Himalaya Purifying Neem Face Wash',
                'brand': 'Himalaya',
                'price': 140.00,
                'category': 'skincare',
                'link': 'https://www.himalayawellness.com/products/personal-care/purifying-neem-face-wash',
                'skin_tones': ['all'],
                'undertones': ['all'],
                'coverage': None,
                'finish': None,
                'shades': None,
                'skin_types': ['oily', 'combination', 'acne-prone'],
                'key_ingredients': ['neem', 'turmeric'],
                'spf': None,
                'key_features': ['antibacterial', 'oil control', 'natural', 'gentle cleansing'],
                'best_for': ['Indian climate', 'monsoon', 'daily cleansing', 'acne prevention'],
                'where_to_buy': ['pharmacies', 'Amazon', 'grocery stores', 'Himalaya stores'],
                'in_stock': True,
                'stock_quantity': 100
            },
            {
                'sku': 'PLM-GRT-SUN-08',
                'product_name': 'Plum Green Tea Day-Light Sunscreen',
                'brand': 'Plum',
                'price': 445.00,
                'category': 'skincare',
                'link': 'https://www.plumgoodness.com/green-tea-day-light-sunscreen-spf-35',
                'skin_tones': ['all'],
                'undertones': ['all'],
                'coverage': None,
                'finish': 'lightweight',
                'shades': None,
                'skin_types': ['all'],
                'key_ingredients': ['green tea', 'zinc oxide', 'titanium dioxide'],
                'spf': 35,
                'key_features': ['broad spectrum', 'lightweight', 'non-greasy', 'natural ingredients'],
                'best_for': ['daily protection', 'Indian sun', 'under makeup', 'sensitive skin'],
                'where_to_buy': ['Nykaa', 'Amazon', 'Plum website', 'health stores'],
                'in_stock': True,
                'stock_quantity': 70
            },
            {
                'sku': 'NYK-MATTE-LIP-09',
                'product_name': 'Nykaa Matte To Last Liquid Lipstick',
                'brand': 'Nykaa',
                'price': 549.00,
                'category': 'lipstick',
                'link': 'https://www.nykaa.com/nykaa-cosmetics-matte-to-last-liquid-lipstick',
                'skin_tones': ['fair', 'medium', 'olive', 'dark'],
                'undertones': ['warm', 'cool', 'neutral'],
                'coverage': 'full',
                'finish': 'matte',
                'shades': ['Amsterdam', 'Beirut', 'Prague', 'Vienna', 'Cairo'],
                'skin_types': ['all'],
                'key_ingredients': ['vitamin E', 'moisturizing oils'],
                'spf': None,
                'key_features': ['smudge-proof', 'kiss-proof', 'long-wearing', 'comfortable'],
                'best_for': ['all-day wear', 'special occasions', 'humid weather'],
                'where_to_buy': ['Nykaa', 'Amazon', 'Nykaa stores'],
                'in_stock': True,
                'stock_quantity': 45
            },
            {
                'sku': 'BTQ-AYU-SKIN-10',
                'product_name': 'Biotique Bio Papaya Face Wash',
                'brand': 'Biotique',
                'price': 185.00,
                'category': 'skincare',
                'link': 'https://www.biotique.com/bio-papaya-revitalizing-tan-removal-scrub',
                'skin_tones': ['all'],
                'undertones': ['all'],
                'coverage': None,
                'finish': None,
                'shades': None,
                'skin_types': ['all', 'dull', 'tanned'],
                'key_ingredients': ['papaya', 'cane sugar', 'coconut oil'],
                'spf': None,
                'key_features': ['tan removal', 'exfoliating', 'natural', 'ayurvedic'],
                'best_for': ['tan removal', 'dull skin', 'natural skincare', 'gentle exfoliation'],
                'where_to_buy': ['Amazon', 'health stores', 'Biotique stores', 'pharmacies'],
                'in_stock': True,
                'stock_quantity': 85
            }
        ]
        
        print(f"Inserting {len(sample_products)} sample products...")
        
        # Insert each product
        for i, product in enumerate(sample_products, 1):
            try:
                await connection.execute("""
                    INSERT INTO public.beauty_products (
                        sku, product_name, brand, price, category, link,
                        skin_tones, undertones, coverage, finish, shades,
                        skin_types, key_ingredients, spf, key_features,
                        best_for, where_to_buy, in_stock, stock_quantity
                    ) VALUES (
                        $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
                        $11, $12, $13, $14, $15, $16, $17, $18, $19
                    )
                """, 
                    product['sku'], product['product_name'], product['brand'],
                    product['price'], product['category'], product['link'],
                    product['skin_tones'], product['undertones'], product['coverage'],
                    product['finish'], product['shades'], product['skin_types'],
                    product['key_ingredients'], product['spf'], product['key_features'],
                    product['best_for'], product['where_to_buy'], product['in_stock'],
                    product['stock_quantity']
                )
                print(f"✓ Inserted product {i}: {product['product_name']}")
                
            except Exception as e:
                print(f"✗ Failed to insert product {i} ({product['product_name']}): {e}")
        
        # Verify insertion
        count = await connection.fetchval("SELECT COUNT(*) FROM public.beauty_products")
        print(f"\nTotal products in database: {count}")
        
        # Show some sample data
        sample_rows = await connection.fetch("""
            SELECT sku, product_name, brand, price, category 
            FROM public.beauty_products 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        
        print("\nSample products:")
        for row in sample_rows:
            print(f"  {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']})")
        
        await connection.close()
        print("\n✓ Beauty products setup completed successfully!")
        return True
        
    except Exception as e:
        print(f"Error setting up beauty products: {e}")
        return False

if __name__ == "__main__":
    print("Setting up beauty products table with sample data...")
    success = asyncio.run(setup_beauty_products())
    
    if success:
        print("Setup completed successfully!")
    else:
        print("Setup failed!")
        sys.exit(1)