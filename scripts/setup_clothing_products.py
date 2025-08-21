#!/usr/bin/env python3
"""
Setup clothing products table with correct schema
"""

import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

async def setup_clothing_table():
    """Setup clothing products table"""
    print("Setting up clothing products table...")
    
    # Connect to database
    db_url = os.getenv('DEMO_DATABASE_URL')
    conn = await asyncpg.connect(db_url)
    
    # Drop existing table if it has wrong schema
    try:
        await conn.execute("DROP TABLE IF EXISTS public.products")
        print("Dropped existing products table")
    except:
        pass
    
    # Create products table with correct schema
    await conn.execute("""
        CREATE TABLE public.products (
            id SERIAL PRIMARY KEY,
            sku VARCHAR(50) UNIQUE,
            product_name VARCHAR(255) NOT NULL,
            category VARCHAR(100) NOT NULL,
            size VARCHAR(20),
            color VARCHAR(50),
            price DECIMAL(10,2) NOT NULL,
            stock_qty INTEGER DEFAULT 0,
            product_image TEXT,
            available BOOLEAN DEFAULT TRUE,
            brand VARCHAR(100) DEFAULT 'Fashion Brand',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Insert clothing products
    clothing_data = [
        ('CLOTH-TS-001', 'Classic Cotton T-Shirt', 'tshirt', 'M', 'Blue', 299.99, 50, 'https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400', 'Trendy Fashion'),
        ('CLOTH-SH-002', 'Formal White Shirt', 'shirt', 'L', 'White', 899.99, 30, 'https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=400', 'Business Wear'),
        ('CLOTH-JE-003', 'Denim Jeans', 'jeans', '32', 'Blue', 1299.99, 25, 'https://images.unsplash.com/photo-1542272604-787c3835535d?w=400', 'Denim Co'),
        ('CLOTH-DR-004', 'Summer Dress', 'dress', 'S', 'Yellow', 799.99, 40, 'https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=400', 'Summer Style'),
        ('CLOTH-TS-005', 'Casual T-Shirt', 'tshirt', 'L', 'Red', 399.99, 60, 'https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=400', 'Casual Wear'),
        ('CLOTH-SH-006', 'Business Shirt', 'shirt', 'M', 'Light Blue', 1199.99, 20, 'https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=400', 'Professional'),
        ('CLOTH-JE-007', 'Skinny Jeans', 'jeans', '30', 'Black', 1399.99, 20, 'https://images.unsplash.com/photo-1475178626620-a4d074967452?w=400', 'Urban Style'),
    ]
    
    for item in clothing_data:
        await conn.execute("""
            INSERT INTO public.products 
            (sku, product_name, category, size, color, price, stock_qty, product_image, brand)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        """, *item)
    
    # Verify
    count = await conn.fetchval("SELECT COUNT(*) FROM public.products")
    print(f"Inserted {count} clothing products")
    
    # Show sample
    products = await conn.fetch("SELECT sku, product_name, price, category FROM public.products LIMIT 5")
    print("\nSample clothing products:")
    for p in products:
        print(f"  {p['sku']}: {p['product_name']} - ₹{p['price']} ({p['category']})")
    
    await conn.close()
    print("Clothing products setup completed!")

if __name__ == "__main__":
    asyncio.run(setup_clothing_table())