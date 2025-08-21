#!/usr/bin/env python3
"""
Simple Beauty Product Data Flow Test
Tests beauty product database queries and simulates the order flow
Logs every detail without complex async dependencies
"""

import os
import sys
import json
import logging
import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid
import asyncpg
import redis
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class SimpleLogger:
    """Simple detailed logger"""
    
    def __init__(self):
        self.test_id = str(uuid.uuid4())[:8]
        self.step = 0
        
        # Setup logging
        os.makedirs('logs', exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - [STEP %(step)03d] - %(message)s',
            handlers=[
                logging.FileHandler(f'logs/beauty_simple_{timestamp}.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('BeautyTest')
    
    def log(self, message: str, data: Any = None):
        """Log with step counter"""
        self.step += 1
        full_msg = f"[TEST_{self.test_id}] {message}"
        
        if data:
            full_msg += f"\n{json.dumps(data, indent=2, default=str)}"
        
        # Use LoggerAdapter to add step info
        adapter = logging.LoggerAdapter(self.logger, {'step': self.step})
        adapter.info(full_msg)

async def test_beauty_database():
    """Test beauty products database directly"""
    logger = SimpleLogger()
    logger.log("🚀 STARTING BEAUTY PRODUCT DATABASE TEST")
    
    try:
        # Setup database connection
        logger.log("🔌 Connecting to Supabase PostgreSQL")
        
        # Get database URL (same pattern as setup script)
        db_url = os.getenv('DEMO_DATABASE_URL')
        if not db_url:
            raise Exception("DEMO_DATABASE_URL environment variable is required")
        
        logger.log("Environment Check", {
            'DATABASE_URL': db_url[:50] + "..." if db_url else "NOT_SET"
        })
        
        # Connect directly using the URL (same as setup script)
        conn = await asyncpg.connect(db_url)
        
        logger.log("✅ Database connected successfully")
        
        # Test 1: Check if beauty_products table exists
        logger.log("📋 Checking beauty_products table existence")
        
        table_exists = await conn.fetchval("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'beauty_products'
            )
        """)
        
        logger.log("Beauty Products Table Status", {'exists': table_exists})
        
        if not table_exists:
            logger.log("❌ beauty_products table not found!")
            return
        
        # Test 2: Get table schema
        logger.log("📊 Fetching table schema")
        
        schema = await conn.fetch("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'beauty_products'
            ORDER BY ordinal_position
        """)
        
        schema_info = [dict(row) for row in schema]
        logger.log("Table Schema", schema_info)
        
        # Test 3: Count total products
        logger.log("🔢 Counting total products")
        
        total_count = await conn.fetchval("""
            SELECT COUNT(*) FROM beauty_products WHERE is_active = true
        """)
        
        logger.log("Total Active Products", {'count': total_count})
        
        # Test 4: Get products by category
        logger.log("📂 Getting products by category")
        
        categories = await conn.fetch("""
            SELECT category, COUNT(*) as count, AVG(price) as avg_price
            FROM beauty_products 
            WHERE is_active = true 
            GROUP BY category 
            ORDER BY count DESC
        """)
        
        category_data = [dict(row) for row in categories]
        logger.log("Products by Category", category_data)
        
        # Test 5: Sample foundation products
        logger.log("💄 Fetching sample foundation products")
        
        foundations = await conn.fetch("""
            SELECT id, sku, product_name, brand, price, coverage, finish, shades
            FROM beauty_products 
            WHERE category = 'foundation' AND is_active = true 
            LIMIT 5
        """)
        
        foundation_data = [dict(row) for row in foundations]
        logger.log("Sample Foundation Products", foundation_data)
        
        # Test 6: Budget products (under ₹1000)
        logger.log("💰 Fetching budget products")
        
        budget_products = await conn.fetch("""
            SELECT id, sku, product_name, brand, price, category
            FROM beauty_products 
            WHERE price <= 1000 AND is_active = true 
            ORDER BY price ASC
            LIMIT 10
        """)
        
        budget_data = [dict(row) for row in budget_products]
        logger.log("Budget Products (≤₹1000)", budget_data)
        
        # Test 7: Products for specific skin tone
        logger.log("🎨 Fetching products for medium skin tone")
        
        medium_tone_products = await conn.fetch("""
            SELECT id, sku, product_name, brand, price, category, skin_tones
            FROM beauty_products 
            WHERE 'medium' = ANY(skin_tones) AND is_active = true 
            LIMIT 5
        """)
        
        medium_tone_data = [dict(row) for row in medium_tone_products]
        logger.log("Medium Skin Tone Products", medium_tone_data)
        
        # Test 8: Simulate order data structure
        logger.log("📦 Simulating beauty product order data")
        
        if foundation_data:
            test_product = foundation_data[0]
            
            # Simulate session data
            session_data = {
                'user_data': {
                    'phone_number': '+919876543210',
                    'name': 'Beauty Test User',
                    'user_active_services': ['beauty'],
                    'user_physical_profile': {
                        'skin_tone': 'medium',
                        'skin_type': 'combination'
                    }
                },
                'beauty': {
                    'service_state': 'product_selected',
                    'selected_product_data': test_product,
                    'consultation_data': {
                        'skin_concerns': ['acne'],
                        'preferences': {'finish': 'matte'}
                    }
                }
            }
            
            logger.log("Sample Session Data", session_data)
            
            # Simulate cart item
            cart_item = {
                'id': str(uuid.uuid4()),
                'product_id': test_product['id'],
                'product_sku': test_product['sku'],
                'product_name': test_product['product_name'],
                'product_type': 'beauty',
                'category': 'foundation',
                'brand': test_product['brand'],
                'price': float(test_product['price']),
                'quantity': 1,
                'beauty_details': {
                    'shade': test_product['shades'][0] if test_product['shades'] else 'Default',
                    'coverage': test_product['coverage'],
                    'finish': test_product['finish']
                },
                'added_at': datetime.now(timezone.utc).isoformat()
            }
            
            logger.log("Sample Cart Item", cart_item)
            
            # Simulate order payload
            order_payload = {
                'mobile_no': '+919876543210',
                'name': 'Beauty Test User',
                'address': 'Test Address, Delhi',
                'product_sku': test_product['sku'],
                'product_details': f"{test_product['product_name']} - {cart_item['beauty_details']['shade']}",
                'quantity': 1
            }
            
            logger.log("Sample Order API Payload", order_payload)
            
            # Simulate order response
            order_response = {
                'success': True,
                'order_id': f"ORD_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'amount': test_product['price'],
                'status': 'created',
                'payment_required': True,
                'created_at': datetime.now(timezone.utc).isoformat()
            }
            
            logger.log("Sample Order API Response", order_response)
        
        # Test 9: Redis session simulation (if Redis is available)
        logger.log("💾 Testing Redis session storage")
        
        try:
            redis_client = redis.Redis(
                host=os.getenv('REDIS_HOST', 'localhost'),
                port=int(os.getenv('REDIS_PORT', '6379')),
                decode_responses=True
            )
            
            # Test Redis connection
            redis_client.ping()
            logger.log("✅ Redis connection successful")
            
            # Store test session
            test_session_key = f"session:+919876543210:test"
            redis_client.setex(
                test_session_key,
                3600,  # 1 hour
                json.dumps(session_data, default=str)
            )
            
            # Retrieve session
            retrieved = redis_client.get(test_session_key)
            if retrieved:
                logger.log("✅ Redis session storage/retrieval successful")
                # Clean up
                redis_client.delete(test_session_key)
            else:
                logger.log("❌ Redis session retrieval failed")
                
        except Exception as redis_error:
            logger.log("⚠️ Redis test skipped", {'error': str(redis_error)})
        
        # Final summary
        logger.log("🎉 DATABASE TEST COMPLETED SUCCESSFULLY")
        
        summary = {
            'test_id': logger.test_id,
            'total_steps': logger.step,
            'table_exists': table_exists,
            'total_products': total_count,
            'categories_found': len(category_data),
            'foundation_samples': len(foundation_data),
            'budget_products': len(budget_data),
            'medium_tone_products': len(medium_tone_data),
            'test_status': 'SUCCESS'
        }
        
        logger.log("FINAL SUMMARY", summary)
        
        await conn.close()
        
    except Exception as e:
        logger.log("💥 TEST FAILED", {'error': str(e), 'type': type(e).__name__})
        raise

if __name__ == "__main__":
    print("🧪 Beauty Product Database Test")
    print("Testing database connectivity and data structures")
    print("-" * 60)
    
    try:
        asyncio.run(test_beauty_database())
        print("\n✅ Test completed successfully!")
        print("📄 Detailed logs saved in logs/beauty_simple_*.log")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        print("📄 Error details in logs/beauty_simple_*.log")
        sys.exit(1)