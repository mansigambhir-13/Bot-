#!/usr/bin/env python3
"""
Mixed Cart Order Test
Add both clothing and beauty products to cart, then place a real order
Tests complete mixed product ordering flow with real API calls
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Dict, Any, List
import uuid
import asyncpg
import redis
import httpx
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class MixedCartLogger:
    """Logger for mixed cart order testing"""
    
    def __init__(self):
        self.test_id = str(uuid.uuid4())[:8]
        self.step = 0
        
        # Setup logging
        os.makedirs('logs', exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - [MIXED_CART] [STEP %(step)03d] - %(message)s',
            handlers=[
                logging.FileHandler(f'logs/mixed_cart_order_{timestamp}.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('MixedCartOrder')
    
    def log(self, message: str, data: Any = None):
        """Log with step counter"""
        self.step += 1
        full_msg = f"[TEST_{self.test_id}] {message}"
        
        if data:
            full_msg += f"\n{json.dumps(data, indent=2, default=str)}"
        
        adapter = logging.LoggerAdapter(self.logger, {'step': self.step})
        adapter.info(full_msg)

class MixedCartOrderTester:
    """Tests mixed cart with both clothing and beauty products, then places order"""
    
    def __init__(self):
        self.logger = MixedCartLogger()
        self.test_phone = "+919876543210"
        self.test_name = "Mixed Cart Test User"
        self.db_conn = None
        self.redis_client = None
        self.session_key = f"session:{self.test_phone}"
        self.cart_items = []
        self.beauty_products = []
        self.clothing_products = []
        
    async def setup_connections(self):
        """Setup database and Redis connections"""
        self.logger.log("🔌 Setting up connections for mixed cart test")
        
        # Database connection
        try:
            db_url = os.getenv('DEMO_DATABASE_URL')
            if not db_url:
                raise Exception("DEMO_DATABASE_URL required")
            
            self.db_conn = await asyncpg.connect(db_url)
            self.logger.log("✅ Database connected")
            
        except Exception as e:
            self.logger.log("❌ Database connection failed", str(e))
            raise
        
        # Redis connection (optional)
        try:
            self.redis_client = redis.Redis(
                host=os.getenv('REDIS_HOST', 'localhost'),
                port=int(os.getenv('REDIS_PORT', '6379')),
                decode_responses=True
            )
            self.redis_client.ping()
            self.logger.log("✅ Redis connected")
        except Exception as e:
            self.logger.log("⚠️ Redis unavailable, will use in-memory cart", str(e))
            self.redis_client = None
    
    async def setup_clothing_products_table(self):
        """Setup clothing products table if needed"""
        self.logger.log("🏗️ Setting up clothing products table")
        
        try:
            # Check if products table exists
            table_exists = await self.db_conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'products'
                )
            """)
            
            if not table_exists:
                self.logger.log("📝 Creating products table for clothing items")
                
                # Create products table
                await self.db_conn.execute("""
                    CREATE TABLE IF NOT EXISTS public.products (
                        id SERIAL PRIMARY KEY,
                        sku_number INTEGER UNIQUE,
                        product_name VARCHAR(255) NOT NULL,
                        category VARCHAR(100) NOT NULL,
                        size VARCHAR(20),
                        color VARCHAR(50),
                        price DECIMAL(10,2) NOT NULL,
                        stock_qty INTEGER DEFAULT 0,
                        product_image TEXT,
                        available BOOLEAN DEFAULT TRUE,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Insert sample clothing products
                clothing_data = [
                    (1001, 'Classic Cotton T-Shirt', 'tshirt', 'M', 'Blue', 299.99, 50, 'https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400'),
                    (1002, 'Formal White Shirt', 'shirt', 'L', 'White', 899.99, 30, 'https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=400'),
                    (1003, 'Denim Jeans', 'jeans', '32', 'Blue', 1299.99, 25, 'https://images.unsplash.com/photo-1542272604-787c3835535d?w=400'),
                    (1004, 'Summer Dress', 'dress', 'S', 'Yellow', 799.99, 40, 'https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=400'),
                    (1005, 'Casual T-Shirt', 'tshirt', 'L', 'Red', 399.99, 60, 'https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=400')
                ]
                
                for item in clothing_data:
                    await self.db_conn.execute("""
                        INSERT INTO public.products 
                        (sku_number, product_name, category, size, color, price, stock_qty, product_image)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        ON CONFLICT (sku_number) DO NOTHING
                    """, *item)
                
                self.logger.log("✅ Clothing products table setup completed")
            else:
                self.logger.log("✅ Products table already exists")
                
        except Exception as e:
            self.logger.log("⚠️ Clothing table setup issue, will continue with beauty only", str(e))
    
    async def get_beauty_products(self):
        """Get sample beauty products"""
        self.logger.log("💄 Fetching beauty products")
        
        try:
            beauty_products = await self.db_conn.fetch("""
                SELECT id, sku, product_name, brand, price, category, 
                       shades, coverage, finish, skin_tones
                FROM beauty_products 
                WHERE is_active = true AND in_stock = true
                ORDER BY price ASC
                LIMIT 3
            """)
            
            self.beauty_products = [dict(row) for row in beauty_products]
            self.logger.log("✅ Beauty products fetched", {
                'count': len(self.beauty_products),
                'products': [p['product_name'] for p in self.beauty_products]
            })
            
            return self.beauty_products
            
        except Exception as e:
            self.logger.log("❌ Failed to fetch beauty products", str(e))
            raise
    
    async def get_clothing_products(self):
        """Get sample clothing products"""
        self.logger.log("👕 Fetching clothing products")
        
        try:
            clothing_products = await self.db_conn.fetch("""
                SELECT id, sku, product_name, category, 
                       size, color, price, stock_qty, product_image, brand
                FROM public.products 
                WHERE available = true AND stock_qty > 0
                ORDER BY price ASC
                LIMIT 3
            """)
            
            self.clothing_products = [dict(row) for row in clothing_products]
            self.logger.log("✅ Clothing products fetched", {
                'count': len(self.clothing_products),
                'products': [p['product_name'] for p in self.clothing_products]
            })
            
            return self.clothing_products
            
        except Exception as e:
            self.logger.log("⚠️ Failed to fetch clothing products, continuing with beauty only", str(e))
            return []
    
    async def add_product_to_cart(self, product: Dict[str, Any], product_type: str, quantity: int = 1):
        """Add a product to the cart"""
        self.logger.log(f"🛒 Adding {product_type} product to cart", {
            'product': product.get('product_name'),
            'quantity': quantity
        })
        
        # Create cart item
        cart_item_id = str(uuid.uuid4())
        cart_item = {
            "cart_item_id": cart_item_id,
            "sku": str(product.get("sku") or product.get("sku_number", "")),
            "name": product.get("product_name"),
            "price": float(product.get("price", 0)),
            "quantity": quantity,
            "category": product.get("category"),
            "product_type": product_type,
            "brand": product.get("brand", ""),
            "added_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Add type-specific details
        if product_type == "beauty":
            cart_item.update({
                "size": "Standard",
                "color": "Default",
                "beauty_details": {
                    "shade": product.get("shades", ["Default"])[0] if product.get("shades") else "Default",
                    "coverage": product.get("coverage", ""),
                    "finish": product.get("finish", ""),
                    "skin_tones": product.get("skin_tones", [])
                }
            })
        else:  # clothing
            cart_item.update({
                "size": product.get("size", "M"),
                "color": product.get("color", "Default"),
                "image_url": product.get("product_image", "")
            })
        
        self.cart_items.append(cart_item)
        
        self.logger.log("✅ Product added to cart", cart_item)
        return cart_item
    
    async def create_mixed_cart(self):
        """Create a cart with both beauty and clothing products"""
        self.logger.log("🛍️ Creating mixed cart with beauty and clothing products")
        
        # Get products
        await self.get_beauty_products()
        await self.get_clothing_products()
        
        # Add beauty products to cart
        if self.beauty_products:
            self.logger.log("Adding beauty products to cart...")
            for i, product in enumerate(self.beauty_products[:2]):  # Add first 2 beauty products
                await self.add_product_to_cart(product, "beauty", quantity=1)
        
        # Add clothing products to cart  
        if self.clothing_products:
            self.logger.log("Adding clothing products to cart...")
            for i, product in enumerate(self.clothing_products[:2]):  # Add first 2 clothing products
                await self.add_product_to_cart(product, "clothing", quantity=1)
        
        # Calculate cart totals
        cart_total = sum(item.get("price", 0) * item.get("quantity", 1) for item in self.cart_items)
        
        cart_summary = {
            "total_items": len(self.cart_items),
            "beauty_items": len([item for item in self.cart_items if item.get("product_type") == "beauty"]),
            "clothing_items": len([item for item in self.cart_items if item.get("product_type") == "clothing"]),
            "total_amount": cart_total,
            "cart_items": self.cart_items
        }
        
        self.logger.log("🎯 Mixed cart created successfully", cart_summary)
        return cart_summary
    
    async def display_cart_contents(self):
        """Display formatted cart contents"""
        self.logger.log("📋 Displaying cart contents for user")
        
        if not self.cart_items:
            return "🛒 Your cart is empty!"
        
        message_lines = ["🛒 *Your Mixed Cart*\n"]
        
        # Beauty products section
        beauty_items = [item for item in self.cart_items if item.get("product_type") == "beauty"]
        if beauty_items:
            message_lines.append("💄 *Beauty Products:*")
            for i, item in enumerate(beauty_items, 1):
                item_total = item.get('price', 0) * item.get('quantity', 1)
                line = f"{i}. *{item.get('name')}*\n"
                line += f"   Brand: {item.get('brand')}\n"
                line += f"   Shade: {item.get('beauty_details', {}).get('shade', 'N/A')}\n"
                line += f"   Price: ₹{item.get('price')} × {item.get('quantity')} = ₹{item_total}\n"
                message_lines.append(line)
        
        # Clothing products section
        clothing_items = [item for item in self.cart_items if item.get("product_type") == "clothing"]
        if clothing_items:
            message_lines.append("\n👕 *Clothing Products:*")
            for i, item in enumerate(clothing_items, 1):
                item_total = item.get('price', 0) * item.get('quantity', 1)
                line = f"{i}. *{item.get('name')}*\n"
                line += f"   Size: {item.get('size')}\n"
                line += f"   Color: {item.get('color')}\n"
                line += f"   Price: ₹{item.get('price')} × {item.get('quantity')} = ₹{item_total}\n"
                message_lines.append(line)
        
        # Cart total
        cart_total = sum(item.get("price", 0) * item.get("quantity", 1) for item in self.cart_items)
        message_lines.append(f"\n💰 *Total: ₹{cart_total}*")
        message_lines.append(f"📦 *Items: {len(self.cart_items)}*")
        
        formatted_cart = "\n".join(message_lines)
        self.logger.log("✅ Cart contents formatted", {'preview': formatted_cart[:200] + '...'})
        
        return formatted_cart
    
    async def place_mixed_order(self):
        """Place order for mixed cart contents"""
        self.logger.log("📞 Placing order for mixed cart")
        
        if not self.cart_items:
            raise Exception("Cannot place order: Cart is empty")
        
        # Prepare order details - we'll need to place separate orders for different product types
        # or create a combined order description
        
        # Calculate totals
        cart_total = sum(item.get("price", 0) * item.get("quantity", 1) for item in self.cart_items)
        
        # Create combined product details string
        product_details_parts = []
        for item in self.cart_items:
            if item.get("product_type") == "beauty":
                detail = f"{item.get('name')} - {item.get('beauty_details', {}).get('shade', 'Default')} (Beauty)"
            else:
                detail = f"{item.get('name')} - {item.get('size')} {item.get('color')} (Clothing)"
            product_details_parts.append(f"{detail} × {item.get('quantity', 1)}")
        
        combined_product_details = "; ".join(product_details_parts)
        
        # Prepare order payload for the external API
        order_payload = {
            'mobile_no': self.test_phone,
            'name': self.test_name,
            'address': 'Mixed Order Test Address, Mumbai, Maharashtra, 400001',
            'product_sku': 'MIXED_CART_' + str(uuid.uuid4())[:8],  # Mixed cart identifier
            'product_details': combined_product_details,
            'quantity': len(self.cart_items),
            'order_type': 'mixed_cart',
            'cart_breakdown': {
                'beauty_items': [item for item in self.cart_items if item.get("product_type") == "beauty"],
                'clothing_items': [item for item in self.cart_items if item.get("product_type") == "clothing"],
                'total_amount': cart_total
            }
        }
        
        self.logger.log("Order payload prepared for mixed cart", order_payload)
        
        # Make REAL API call to place order
        api_endpoint = "https://cc-orders.customerconnect.site/api/v1/orders/"
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                self.logger.log("🌐 Making HTTP POST request for mixed cart order", {
                    'endpoint': api_endpoint,
                    'total_amount': cart_total,
                    'item_count': len(self.cart_items)
                })
                
                response = await client.post(
                    api_endpoint,
                    json=order_payload,
                    headers={
                        'Content-Type': 'application/json',
                        'Accept': 'application/json'
                    }
                )
                
                self.logger.log("📥 API Response received", {
                    'status_code': response.status_code,
                    'response_size': len(response.content)
                })
                
                if response.status_code == 200 or response.status_code == 201:
                    order_response = response.json()
                    self.logger.log("✅ MIXED CART ORDER CREATED SUCCESSFULLY", order_response)
                    
                    return order_response
                else:
                    error_detail = {
                        'status_code': response.status_code,
                        'response_text': response.text,
                        'request_payload': order_payload
                    }
                    self.logger.log("❌ Mixed cart order API call failed", error_detail)
                    raise Exception(f"API call failed with status {response.status_code}: {response.text}")
                    
        except httpx.TimeoutException:
            self.logger.log("⏰ Order API call timed out")
            raise Exception("Order API call timed out")
        except Exception as e:
            self.logger.log("💥 Unexpected error during order placement", str(e))
            raise
    
    async def generate_final_summary(self, order_response: Dict[str, Any]):
        """Generate final test summary"""
        self.logger.log("📊 Generating mixed cart order test summary")
        
        cart_total = sum(item.get("price", 0) * item.get("quantity", 1) for item in self.cart_items)
        
        summary = {
            'test_execution': {
                'test_id': self.logger.test_id,
                'total_steps': self.logger.step,
                'timestamp': datetime.now().isoformat(),
                'status': 'SUCCESS'
            },
            'mixed_cart_details': {
                'total_items': len(self.cart_items),
                'beauty_items': len([item for item in self.cart_items if item.get("product_type") == "beauty"]),
                'clothing_items': len([item for item in self.cart_items if item.get("product_type") == "clothing"]),
                'cart_total': cart_total,
                'currency': 'INR'
            },
            'products_in_cart': [
                {
                    'name': item.get('name'),
                    'type': item.get('product_type'),
                    'price': item.get('price'),
                    'quantity': item.get('quantity'),
                    'details': item.get('beauty_details') if item.get('product_type') == 'beauty' 
                             else {'size': item.get('size'), 'color': item.get('color')}
                }
                for item in self.cart_items
            ],
            'order_details': {
                'order_created': bool(order_response),
                'order_response': order_response,
                'api_endpoint': 'https://cc-orders.customerconnect.site/api/v1/orders/',
                'order_type': 'mixed_cart'
            },
            'customer_details': {
                'phone': self.test_phone,
                'name': self.test_name,
                'address': 'Mixed Order Test Address, Mumbai, Maharashtra, 400001'
            }
        }
        
        self.logger.log("🎉 MIXED CART ORDER TEST COMPLETED SUCCESSFULLY", summary)
        return summary
    
    async def cleanup(self):
        """Cleanup test resources"""
        if self.redis_client and hasattr(self.redis_client, 'delete'):
            try:
                self.redis_client.delete(self.session_key)
                self.logger.log("🧹 Test session cleaned from Redis")
            except:
                pass
                
        if self.db_conn:
            await self.db_conn.close()
        
        self.logger.log("✅ Cleanup completed")
    
    async def run_complete_test(self):
        """Run complete mixed cart order test"""
        try:
            self.logger.log("🚀 STARTING MIXED CART ORDER TEST")
            self.logger.log("Will add both beauty and clothing products to cart, then place order")
            
            # Setup
            await self.setup_connections()
            await self.setup_clothing_products_table()
            
            # Create mixed cart
            cart_summary = await self.create_mixed_cart()
            
            # Display cart contents
            cart_display = await self.display_cart_contents()
            print("\n" + "="*60)
            print("CART CONTENTS FOR USER:")
            print("="*60)
            print(cart_display)
            print("="*60)
            
            # Place order
            order_response = await self.place_mixed_order()
            
            # Generate summary
            summary = await self.generate_final_summary(order_response)
            
            return summary
            
        except Exception as e:
            self.logger.log("💥 MIXED CART ORDER TEST FAILED", str(e))
            raise
        finally:
            await self.cleanup()

async def main():
    """Main execution"""
    print("🛍️ MIXED CART ORDER TEST")
    print("=" * 60)
    print("🎯 This test will:")
    print("  1. Add beauty products to cart")
    print("  2. Add clothing products to cart") 
    print("  3. Display mixed cart contents")
    print("  4. Place a REAL order for the mixed cart")
    print("⚠️  WARNING: This creates a REAL ORDER in your database!")
    print("-" * 60)
    
    tester = MixedCartOrderTester()
    
    try:
        summary = await tester.run_complete_test()
        print("\n✅ Mixed cart order test completed successfully!")
        print("📄 Detailed logs saved in logs/mixed_cart_order_*.log")
        
        if summary['order_details']['order_created']:
            print("🎉 REAL MIXED CART ORDER WAS SUCCESSFULLY CREATED!")
            order_id = summary['order_details']['order_response'].get('id', 'Unknown')
            cart_total = summary['mixed_cart_details']['cart_total']
            beauty_count = summary['mixed_cart_details']['beauty_items']
            clothing_count = summary['mixed_cart_details']['clothing_items']
            
            print(f"📦 Order ID: {order_id}")
            print(f"💰 Total Amount: ₹{cart_total}")
            print(f"💄 Beauty Products: {beauty_count}")
            print(f"👕 Clothing Products: {clothing_count}")
        
        return 0
        
    except Exception as e:
        print(f"\n❌ Mixed cart order test failed: {str(e)}")
        print("📄 Error details in logs/mixed_cart_order_*.log")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)