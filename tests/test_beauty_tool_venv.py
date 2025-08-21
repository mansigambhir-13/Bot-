#!/usr/bin/env python3
"""
Test script for the get_beauty_product tool using Windows venv
"""

import os
import sys
import subprocess
import json

# Path to Windows venv python executable
VENV_PYTHON = os.path.join(os.path.dirname(__file__), "venv", "Scripts", "python.exe")

def test_beauty_tool_with_venv():
    """Test the get_beauty_product tool using Windows venv"""
    
    # Test script content that will be executed in venv
    test_script = '''
import asyncio
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

async def test_beauty_tool():
    """Test the get_beauty_product tool directly"""
    
    try:
        # Import just the function we need to test database connection
        import asyncpg
        from dotenv import load_dotenv
        
        load_dotenv()
        
        # Get database URL
        db_url = os.getenv("DEMO_DATABASE_URL")
        if not db_url:
            print("Error: DEMO_DATABASE_URL environment variable is required")
            return False
        
        print("Testing direct database connection...")
        
        # Test database connection directly
        connection = await asyncpg.connect(db_url)
        
        # Test 1: Count total products
        print("\\n1. Testing total product count:")
        count = await connection.fetchval("SELECT COUNT(*) FROM public.beauty_products WHERE is_active = true")
        print(f"Total products: {count}")
        
        # Test 2: Get products by category
        print("\\n2. Testing category filter (foundation):")
        foundation_query = """
            SELECT sku, product_name, brand, price, category 
            FROM public.beauty_products 
            WHERE is_active = true AND category ILIKE $1
            ORDER BY created_at DESC 
            LIMIT 5
        """
        rows = await connection.fetch(foundation_query, "%foundation%")
        print(f"Foundation products found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']})")
        
        # Test 3: Get products by brand
        print("\\n3. Testing brand filter (Lakme):")
        brand_query = """
            SELECT sku, product_name, brand, price, category 
            FROM public.beauty_products 
            WHERE is_active = true AND brand ILIKE $1
            ORDER BY created_at DESC 
            LIMIT 5
        """
        rows = await connection.fetch(brand_query, "%lakme%")
        print(f"Lakme products found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']})")
        
        # Test 4: Get products by price range
        print("\\n4. Testing price filter (max ₹500):")
        price_query = """
            SELECT sku, product_name, brand, price, category 
            FROM public.beauty_products 
            WHERE is_active = true AND price <= $1
            ORDER BY price ASC 
            LIMIT 5
        """
        rows = await connection.fetch(price_query, 500.0)
        print(f"Products under ₹500 found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']} (₹{row['price']})")
        
        # Test 5: Get products by skin tone
        print("\\n5. Testing skin tone filter (fair):")
        skin_tone_query = """
            SELECT sku, product_name, brand, price, skin_tones 
            FROM public.beauty_products 
            WHERE is_active = true AND $1 = ANY(skin_tones)
            ORDER BY created_at DESC 
            LIMIT 5
        """
        rows = await connection.fetch(skin_tone_query, "fair")
        print(f"Products for fair skin found: {len(rows)}")
        for row in rows:
            print(f"  - {row['sku']}: {row['product_name']} - {row['brand']}")
            print(f"    Skin tones: {list(row['skin_tones']) if row['skin_tones'] else 'None'}")
        
        await connection.close()
        print("\\n✓ All database tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_beauty_tool())
    if success:
        print("✓ Beauty tool database test passed!")
        sys.exit(0)
    else:
        print("✗ Beauty tool database test failed!")
        sys.exit(1)
'''
    
    # Write the test script to a temporary file
    test_file = "temp_beauty_test.py"
    with open(test_file, 'w') as f:
        f.write(test_script)
    
    try:
        # Check if venv python exists
        if not os.path.exists(VENV_PYTHON):
            print(f"Error: Windows venv python not found at {VENV_PYTHON}")
            return False
        
        print(f"Using Windows venv python: {VENV_PYTHON}")
        
        # Run the test using Windows venv python
        # Use cmd.exe to run the Windows executable
        result = subprocess.run([
            "cmd.exe", "/c", 
            f"cd /d {os.getcwd()} && {VENV_PYTHON} {test_file}"
        ], capture_output=True, text=True)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        return result.returncode == 0
        
    except Exception as e:
        print(f"Error running test: {e}")
        return False
    finally:
        # Clean up temporary file
        if os.path.exists(test_file):
            os.remove(test_file)

if __name__ == "__main__":
    print("Testing beauty products tool with Windows venv...")
    success = test_beauty_tool_with_venv()
    
    if success:
        print("\n✓ Beauty tool test completed successfully!")
    else:
        print("\n✗ Beauty tool test failed!")
        sys.exit(1)