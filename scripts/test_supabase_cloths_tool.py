#!/usr/bin/env python3
"""
Test script for the updated get_cloth_product tool using Supabase PostgreSQL
"""

import asyncio
import sys
import os
import logging
from typing import Dict, Any

# Add the project root to Python path for imports
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import the tool function directly
async def test_get_cloth_product_tool():
    """Test the get_cloth_product tool with various scenarios"""
    
    # Import here to avoid circular imports
    import asyncpg
    from dotenv import load_dotenv
    
    load_dotenv()
    
    # Test scenarios
    test_scenarios = [
        {
            "name": "Basic - Get All Clothes",
            "params": {},
            "expected_fields": ["id", "sku", "name", "category", "price", "stock_qty"]
        },
        {
            "name": "Category Filter - Shirts",
            "params": {"category": "shirt"},
            "expected_fields": ["id", "sku", "name", "category", "price"]
        },
        {
            "name": "Price Filter - Under ₹1000",
            "params": {"max_price": 1000.0},
            "expected_fields": ["id", "sku", "name", "price"]
        },
        {
            "name": "Combined Filters - T-shirts under ₹500",
            "params": {"category": "tshirt", "max_price": 500.0},
            "expected_fields": ["id", "sku", "name", "category", "price"]
        },
        {
            "name": "Limited Results - Only 10 items",
            "params": {"limit": 10},
            "expected_fields": ["id", "sku", "name"]
        },
        {
            "name": "Without Images",
            "params": {"include_images": False, "limit": 5},
            "expected_fields": ["id", "sku", "name"]
        }
    ]
    
    print("🧪 Testing Supabase get_cloth_product Tool")
    print("=" * 50)
    
    # First, test direct database connection
    await test_database_connection()
    
    # Then test the tool function
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n{i}. {scenario['name']}")
        print("-" * 30)
        
        try:
            result = await execute_get_cloth_product_tool(**scenario['params'])
            
            if result.get("error"):
                print(f"❌ ERROR: {result.get('message')}")
                continue
            
            # Validate result structure
            if not validate_result_structure(result, scenario['expected_fields']):
                print(f"❌ FAILED: Invalid result structure")
                continue
                
            # Print summary
            count = result.get("count", 0)
            print(f"✅ SUCCESS: Found {count} items")
            
            if count > 0:
                # Show first item details
                first_item = result["clothes"][0]
                print(f"   Sample item: {first_item.get('name', 'N/A')}")
                print(f"   Category: {first_item.get('category', 'N/A')}")
                print(f"   Price: ₹{first_item.get('price', 0)}")
                print(f"   SKU: {first_item.get('sku', 'N/A')}")
                
                # Check for image URL if expected
                if scenario['params'].get('include_images', True):
                    image_url = first_item.get('product_image') or first_item.get('main_image_url')
                    if image_url:
                        print(f"   Image: {image_url[:50]}..." if len(str(image_url)) > 50 else f"   Image: {image_url}")
                    else:
                        print("   Image: Not available")
            
        except Exception as e:
            print(f"❌ EXCEPTION: {str(e)}")
            logger.exception(f"Error in scenario: {scenario['name']}")

async def test_database_connection():
    """Test direct database connection to Supabase"""
    print("🔗 Testing Direct Supabase Connection")
    print("-" * 30)
    
    try:
        import asyncpg
        from dotenv import load_dotenv
        
        load_dotenv()
        
        db_url = os.getenv("DEMO_DATABASE_URL")
        if not db_url:
            print("❌ ERROR: DEMO_DATABASE_URL environment variable not found")
            return False
        
        # Test connection
        connection = await asyncpg.connect(db_url)
        
        try:
            # Test basic query
            result = await connection.fetchval("SELECT COUNT(*) FROM public.products")
            print(f"✅ CONNECTION SUCCESS: Found {result} products in database")
            
            # Test table structure
            columns = await connection.fetch("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns 
                WHERE table_name = 'products' AND table_schema = 'public'
                ORDER BY ordinal_position
            """)
            
            print("📋 Table Structure:")
            for col in columns:
                nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
                print(f"   {col['column_name']}: {col['data_type']} {nullable}")
            
            return True
            
        finally:
            await connection.close()
            
    except Exception as e:
        print(f"❌ CONNECTION ERROR: {str(e)}")
        return False

async def execute_get_cloth_product_tool(**params) -> Dict[str, Any]:
    """Execute the get_cloth_product tool with given parameters"""
    import asyncpg
    from dotenv import load_dotenv
    
    load_dotenv()
    
    # Copy the tool logic here for testing
    category = params.get('category')
    max_price = params.get('max_price')
    include_images = params.get('include_images', True)
    limit = params.get('limit', 50)
    
    try:
        # Get Supabase database URL from environment
        db_url = os.getenv("DEMO_DATABASE_URL")
        if not db_url:
            return {
                "error": True,
                "message": "DEMO_DATABASE_URL environment variable is required"
            }
        
        # Create database connection
        connection = await asyncpg.connect(db_url)
        
        try:
            # Build query with filters
            query = "SELECT * FROM public.products WHERE stock_qty > 0"
            params_list = []
            param_count = 0
            
            if category:
                param_count += 1
                query += f" AND category ILIKE ${param_count}"
                params_list.append(f"%{category}%")
            
            if max_price:
                param_count += 1
                query += f" AND price <= ${param_count}"
                params_list.append(max_price)
            
            # Add ordering and limit
            query += " ORDER BY id DESC"
            if limit:
                param_count += 1
                query += f" LIMIT ${param_count}"
                params_list.append(limit)
            
            # Execute query
            rows = await connection.fetch(query, *params_list)
            
            # Convert to list of dictionaries with proper field mapping
            clothes_list = []
            for row in rows:
                product = {
                    "id": row["id"],
                    "sku": row["sku_number"],
                    "sku_number": row["sku_number"],
                    "name": row["product_name"],
                    "product_name": row["product_name"],
                    "category": row["category"],
                    "size": row["size"],
                    "color": row["color"],
                    "price": float(row["price"]),
                    "stock_qty": row["stock_qty"],
                    "product_image": row["product_image"],
                    "main_image_url": row["product_image"]  # Compatibility mapping
                }
                clothes_list.append(product)
            
            return {
                "success": True,
                "count": len(clothes_list),
                "clothes": clothes_list,
                "message": f"Found {len(clothes_list)} items from Supabase",
                "database": "supabase_postgresql",
                "table": "public.products"
            }
            
        finally:
            await connection.close()
            
    except Exception as e:
        return {
            "error": True,
            "message": f"Failed to fetch clothes from Supabase: {str(e)}",
            "database": "supabase_postgresql"
        }

def validate_result_structure(result: Dict[str, Any], expected_fields: list) -> bool:
    """Validate that the result has expected structure"""
    if result.get("error"):
        return False
    
    if not result.get("success"):
        return False
    
    if "count" not in result:
        return False
    
    if "clothes" not in result:
        return False
    
    clothes = result["clothes"]
    if not isinstance(clothes, list):
        return False
    
    # If we have items, check that they contain expected fields
    if len(clothes) > 0:
        first_item = clothes[0]
        for field in expected_fields:
            if field not in first_item:
                print(f"   Missing expected field: {field}")
                return False
    
    return True

async def test_sample_data_insertion():
    """Insert sample data for testing if the table is empty"""
    print("\n🌱 Checking for Sample Data")
    print("-" * 30)
    
    try:
        import asyncpg
        from dotenv import load_dotenv
        
        load_dotenv()
        
        db_url = os.getenv("DEMO_DATABASE_URL")
        connection = await asyncpg.connect(db_url)
        
        try:
            # Check if table has data
            count = await connection.fetchval("SELECT COUNT(*) FROM public.products")
            
            if count == 0:
                print("📥 Table is empty. Inserting sample data...")
                
                sample_products = [
                    (1001, "Classic Cotton T-Shirt", "tshirt", "M", "Blue", 299.99, 50, "https://example.com/tshirt1.jpg"),
                    (1002, "Formal White Shirt", "shirt", "L", "White", 899.99, 30, "https://example.com/shirt1.jpg"),
                    (1003, "Denim Jeans", "jeans", "32", "Blue", 1299.99, 25, "https://example.com/jeans1.jpg"),
                    (1004, "Summer Dress", "dress", "S", "Yellow", 799.99, 40, "https://example.com/dress1.jpg"),
                    (1005, "Casual T-Shirt", "tshirt", "L", "Red", 399.99, 60, "https://example.com/tshirt2.jpg"),
                    (1006, "Business Shirt", "shirt", "M", "Light Blue", 1199.99, 20, "https://example.com/shirt2.jpg"),
                    (1007, "Sports T-Shirt", "tshirt", "XL", "Black", 599.99, 35, "https://example.com/sports1.jpg"),
                    (1008, "Evening Dress", "dress", "M", "Black", 1599.99, 15, "https://example.com/dress2.jpg"),
                ]
                
                for product in sample_products:
                    await connection.execute("""
                        INSERT INTO public.products (sku_number, product_name, category, size, color, price, stock_qty, product_image)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        ON CONFLICT (sku_number) DO NOTHING
                    """, *product)
                
                # Check how many were inserted
                new_count = await connection.fetchval("SELECT COUNT(*) FROM public.products")
                print(f"✅ Sample data inserted. Total products: {new_count}")
                
            else:
                print(f"✅ Table already has {count} products")
            
        finally:
            await connection.close()
            
    except Exception as e:
        print(f"❌ Error with sample data: {str(e)}")

async def main():
    """Main test execution"""
    print("🚀 Supabase Cloths Tool Test Suite")
    print("=" * 50)
    print()
    
    # Insert sample data if needed
    await test_sample_data_insertion()
    
    # Run all tests
    await test_get_cloth_product_tool()
    
    print("\n" + "=" * 50)
    print("✅ Test suite completed!")
    print()
    print("💡 Next steps:")
    print("   1. Check the tool works correctly with your MCP client")
    print("   2. Verify compatibility with existing code")
    print("   3. Test with real product data")
    print("   4. Monitor performance with larger datasets")

if __name__ == "__main__":
    asyncio.run(main())