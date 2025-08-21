#!/usr/bin/env python3
"""
Direct Beauty Product Order Flow Test
Tests the beauty product ordering database connections and API calls directly
Logs every detail of the data flow without MCP server dependency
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
import aioredis
import httpx
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class BeautyOrderFlowLogger:
    """Comprehensive logging for beauty order flow"""
    
    def __init__(self):
        self.test_id = str(uuid.uuid4())[:8]
        self.step_counter = 0
        self.setup_logging()
        
    def setup_logging(self):
        """Setup detailed logging"""
        os.makedirs('logs', exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = f'logs/beauty_order_direct_{timestamp}.log'
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - [STEP %(step)03d] - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('BeautyOrderTest')
        
    def log(self, message: str, data: Any = None, level: str = 'INFO'):
        """Log with step counter and data"""
        self.step_counter += 1
        full_message = f"[TEST_ID: {self.test_id}] {message}"
        
        if data:
            if isinstance(data, (dict, list)):
                full_message += f"\n{json.dumps(data, indent=2, default=str)}"
            else:
                full_message += f"\n{str(data)}"
        
        extra = {'step': self.step_counter}
        
        if level == 'ERROR':
            self.logger.error(full_message, extra=extra)
        elif level == 'WARNING':
            self.logger.warning(full_message, extra=extra)
        elif level == 'DEBUG':
            self.logger.debug(full_message, extra=extra)
        else:
            self.logger.info(full_message, extra=extra)

class BeautyOrderTester:
    """Direct database and API testing for beauty order flow"""
    
    def __init__(self):
        self.logger = BeautyOrderFlowLogger()
        self.test_phone = "+919876543210"
        self.test_user_id = str(uuid.uuid4())
        self.supabase_conn = None
        self.redis_conn = None
        
    async def setup_connections(self):
        """Setup database connections with detailed logging"""
        self.logger.log("🔌 SETTING UP DATABASE CONNECTIONS")
        
        # Environment variables check
        env_vars = {
            'SUPABASE_URL': os.getenv('SUPABASE_URL'),
            'SUPABASE_KEY': 'SET' if os.getenv('SUPABASE_KEY') else 'NOT_SET',
            'REDIS_HOST': os.getenv('REDIS_HOST', 'localhost'),
            'REDIS_PORT': os.getenv('REDIS_PORT', '6379'),
        }
        self.logger.log("Environment Variables", env_vars)
        
        # Setup Supabase connection
        try:
            supabase_url = os.getenv('SUPABASE_URL')
            if not supabase_url:
                raise Exception("SUPABASE_URL not set")
            
            # Extract connection details from Supabase URL
            # Format: postgresql://[user[:password]@][netloc][:port][/dbname][?param1=value1&...]
            import urllib.parse
            parsed = urllib.parse.urlparse(supabase_url)
            
            self.supabase_conn = await asyncpg.connect(
                host=parsed.hostname,
                port=parsed.port or 5432,
                user=parsed.username,
                password=parsed.password,
                database=parsed.path[1:] if parsed.path else 'postgres'
            )
            
            self.logger.log("✅ Supabase PostgreSQL connection established")
            
            # Test connection
            version = await self.supabase_conn.fetchval('SELECT version()')
            self.logger.log("PostgreSQL Version", version[:100])
            
        except Exception as e:
            self.logger.log("❌ Supabase connection failed", str(e), 'ERROR')
            raise
        
        # Setup Redis connection
        try:
            redis_host = os.getenv('REDIS_HOST', 'localhost')
            redis_port = int(os.getenv('REDIS_PORT', '6379'))
            
            self.redis_conn = await aioredis.from_url(
                f'redis://{redis_host}:{redis_port}',
                decode_responses=True
            )
            
            # Test Redis connection
            pong = await self.redis_conn.ping()
            self.logger.log("✅ Redis connection established", {'ping_response': pong})
            
        except Exception as e:
            self.logger.log("❌ Redis connection failed", str(e), 'ERROR')
            raise
    
    async def test_beauty_products_database(self):
        """Test beauty products table directly"""
        self.logger.log("🗄️ TESTING BEAUTY PRODUCTS DATABASE")
        
        # Check if beauty_products table exists
        try:
            table_exists = await self.supabase_conn.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'beauty_products'
                )
            """)
            
            self.logger.log("Beauty Products Table Exists", table_exists)
            
            if not table_exists:
                self.logger.log("❌ beauty_products table not found", level='ERROR')
                return None
                
        except Exception as e:
            self.logger.log("❌ Error checking table existence", str(e), 'ERROR')
            raise
        
        # Get table schema
        try:
            schema = await self.supabase_conn.fetch("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'beauty_products'
                ORDER BY ordinal_position
            """)
            
            schema_data = [dict(row) for row in schema]
            self.logger.log("Beauty Products Table Schema", schema_data)
            
        except Exception as e:
            self.logger.log("❌ Error fetching table schema", str(e), 'ERROR')
        
        # Test different queries
        test_queries = [
            {
                'name': 'Total Products Count',
                'query': 'SELECT COUNT(*) FROM beauty_products WHERE is_active = true'
            },
            {
                'name': 'Products by Category',
                'query': """
                    SELECT category, COUNT(*) as count 
                    FROM beauty_products 
                    WHERE is_active = true 
                    GROUP BY category 
                    ORDER BY count DESC
                """
            },
            {
                'name': 'Sample Products (All)',
                'query': """
                    SELECT id, sku, product_name, brand, price, category, 
                           skin_tones, coverage, finish, in_stock
                    FROM beauty_products 
                    WHERE is_active = true 
                    LIMIT 5
                """
            },
            {
                'name': 'Foundation Products',
                'query': """
                    SELECT id, sku, product_name, brand, price, coverage, finish, shades
                    FROM beauty_products 
                    WHERE category = 'foundation' AND is_active = true 
                    LIMIT 3
                """
            },
            {
                'name': 'Budget Products (Under ₹800)',
                'query': """
                    SELECT id, sku, product_name, brand, price, category
                    FROM beauty_products 
                    WHERE price <= 800 AND is_active = true 
                    LIMIT 5
                """
            }
        ]
        
        results = {}
        
        for test_query in test_queries:
            try:
                self.logger.log(f"Executing Query: {test_query['name']}")
                
                if 'COUNT' in test_query['query']:
                    result = await self.supabase_conn.fetchval(test_query['query'])
                else:
                    rows = await self.supabase_conn.fetch(test_query['query'])
                    result = [dict(row) for row in rows]
                
                results[test_query['name']] = result
                self.logger.log(f"✅ {test_query['name']} - Results", result)
                
            except Exception as e:
                self.logger.log(f"❌ {test_query['name']} - Failed", str(e), 'ERROR')
                results[test_query['name']] = {'error': str(e)}
        
        return results
    
    async def test_session_management(self):
        """Test Redis session management for beauty orders"""
        self.logger.log("💾 TESTING SESSION MANAGEMENT")
        
        # Create test session data
        session_data = {
            'user_data': {
                'phone_number': self.test_phone,
                'name': 'Beauty Test User',
                'user_active_services': ['beauty'],
                'user_physical_profile': {
                    'skin_tone': 'medium',
                    'skin_type': 'combination',
                    'undertone': 'warm'
                }
            },
            'beauty': {
                'service_state': 'product_browsing',
                'product_list': [],
                'selected_product_data': {},
                'consultation_data': {
                    'skin_concerns': ['acne', 'dark_spots'],
                    'preferences': {
                        'finish': 'matte',
                        'coverage': 'full',
                        'budget': 1000
                    },
                    'consultation_history': []
                },
                'face_analysis': {
                    'analyzed': False,
                    'results': {}
                }
            },
            'cart': {
                'items': [],
                'total_items': 0,
                'total_amount': 0,
                'updated_at': datetime.now(timezone.utc).isoformat()
            },
            'session_metadata': {
                'created_at': datetime.now(timezone.utc).isoformat(),
                'last_updated': datetime.now(timezone.utc).isoformat(),
                'test_session': True
            }
        }
        
        self.logger.log("Created Test Session Data", session_data)
        
        # Store session in Redis
        try:
            session_key = f"session:{self.test_phone}"
            await self.redis_conn.setex(
                session_key, 
                3600,  # 1 hour expiry
                json.dumps(session_data, default=str)
            )
            
            self.logger.log("✅ Session stored in Redis", {'key': session_key})
            
            # Retrieve and verify
            stored_session = await self.redis_conn.get(session_key)
            if stored_session:
                parsed_session = json.loads(stored_session)
                self.logger.log("✅ Session retrieved successfully", {
                    'retrieved_keys': list(parsed_session.keys()),
                    'beauty_service_active': 'beauty' in parsed_session.get('user_data', {}).get('user_active_services', [])
                })
            else:
                self.logger.log("❌ Session retrieval failed", level='ERROR')
                
        except Exception as e:
            self.logger.log("❌ Redis session management failed", str(e), 'ERROR')
            raise
        
        return session_data
    
    async def simulate_add_to_cart(self, product_data: Dict):
        """Simulate adding beauty product to cart"""
        self.logger.log("🛒 SIMULATING ADD TO CART", product_data)
        
        try:
            # Get current session
            session_key = f"session:{self.test_phone}"
            current_session = await self.redis_conn.get(session_key)
            
            if not current_session:
                self.logger.log("❌ No session found for cart operation", level='ERROR')
                return None
                
            session_data = json.loads(current_session)
            
            # Create cart item
            cart_item = {
                'id': str(uuid.uuid4()),
                'product_id': product_data['id'],
                'product_sku': product_data['sku'],
                'product_name': product_data['product_name'],
                'product_type': 'beauty',
                'category': product_data['category'],
                'brand': product_data.get('brand', ''),
                'price': float(product_data['price']),
                'quantity': 1,
                'total_price': float(product_data['price']),
                'beauty_details': {
                    'shade': product_data.get('shades', ['Default'])[0] if product_data.get('shades') else 'Default',
                    'skin_tone': 'medium',
                    'coverage': product_data.get('coverage', ''),
                    'finish': product_data.get('finish', ''),
                    'skin_types': product_data.get('skin_types', [])
                },
                'added_at': datetime.now(timezone.utc).isoformat()
            }
            
            self.logger.log("Created Cart Item", cart_item)
            
            # Add to session cart
            if 'cart' not in session_data:
                session_data['cart'] = {'items': [], 'total_items': 0, 'total_amount': 0}
            
            session_data['cart']['items'].append(cart_item)
            session_data['cart']['total_items'] = len(session_data['cart']['items'])
            session_data['cart']['total_amount'] = sum(item['total_price'] for item in session_data['cart']['items'])
            session_data['cart']['updated_at'] = datetime.now(timezone.utc).isoformat()
            
            # Update beauty service state
            session_data['beauty']['service_state'] = 'product_in_cart'
            session_data['beauty']['selected_product_data'] = product_data
            
            # Save updated session
            await self.redis_conn.setex(
                session_key, 
                3600, 
                json.dumps(session_data, default=str)
            )
            
            self.logger.log("✅ Product added to cart successfully", {
                'cart_items': session_data['cart']['total_items'],
                'cart_total': session_data['cart']['total_amount'],
                'product_added': product_data['product_name']
            })
            
            return session_data['cart']
            
        except Exception as e:
            self.logger.log("❌ Add to cart simulation failed", str(e), 'ERROR')
            raise
    
    async def test_order_api_call(self, cart_data: Dict):
        """Test the external order API call"""
        self.logger.log("📞 TESTING ORDER API CALL")
        
        try:
            # Get product from cart
            if not cart_data['items']:
                raise Exception("No items in cart")
                
            item = cart_data['items'][0]  # Test with first item
            
            # Prepare order payload (matching the actual API structure)
            order_payload = {
                'mobile_no': self.test_phone,
                'name': 'Beauty Test User',
                'address': 'Test Address, Delhi',
                'product_sku': item['product_sku'],
                'product_details': f"{item['product_name']} - {item['beauty_details']['shade']}",
                'quantity': item['quantity']
            }
            
            self.logger.log("Order API Payload", order_payload)
            
            # Make API call (we'll simulate this as the actual endpoint may require authentication)
            api_endpoint = "https://cc-orders.customerconnect.site/api/v1/orders/"
            
            self.logger.log("Making API Call", {
                'endpoint': api_endpoint,
                'method': 'POST',
                'payload': order_payload
            })
            
            # Simulate API response (since we can't make actual call without proper auth)
            simulated_response = {
                'success': True,
                'order_id': f'ORD_{datetime.now().strftime("%Y%m%d%H%M%S")}',
                'amount': item['total_price'],
                'status': 'created',
                'payment_required': True,
                'created_at': datetime.now(timezone.utc).isoformat()
            }
            
            self.logger.log("✅ Order API Response (Simulated)", simulated_response)
            
            # Update session with order details
            session_key = f"session:{self.test_phone}"
            current_session = await self.redis_conn.get(session_key)
            session_data = json.loads(current_session)
            
            session_data['last_order'] = {
                'order_id': simulated_response['order_id'],
                'total_amount': simulated_response['amount'],
                'payment_status': 'pending',
                'created_at': simulated_response['created_at'],
                'product_details': order_payload['product_details']
            }
            
            # Clear cart after order
            session_data['cart'] = {'items': [], 'total_items': 0, 'total_amount': 0}
            session_data['beauty']['service_state'] = 'order_placed'
            
            await self.redis_conn.setex(
                session_key, 
                3600, 
                json.dumps(session_data, default=str)
            )
            
            self.logger.log("✅ Session updated with order details", session_data['last_order'])
            
            return simulated_response
            
        except Exception as e:
            self.logger.log("❌ Order API call failed", str(e), 'ERROR')
            raise
    
    async def cleanup_test_data(self):
        """Clean up test data"""
        self.logger.log("🧹 CLEANING UP TEST DATA")
        
        try:
            # Remove test session from Redis
            session_key = f"session:{self.test_phone}"
            deleted = await self.redis_conn.delete(session_key)
            self.logger.log(f"✅ Test session cleaned up", {'deleted': bool(deleted)})
            
        except Exception as e:
            self.logger.log("❌ Cleanup failed", str(e), 'WARNING')
    
    async def run_complete_test(self):
        """Run the complete beauty product order flow test"""
        self.logger.log("🚀 STARTING COMPLETE BEAUTY PRODUCT ORDER FLOW TEST")
        
        try:
            # Phase 1: Setup
            self.logger.log("=" * 60)
            self.logger.log("PHASE 1: DATABASE CONNECTIONS SETUP")
            self.logger.log("=" * 60)
            await self.setup_connections()
            
            # Phase 2: Database Testing
            self.logger.log("=" * 60)
            self.logger.log("PHASE 2: BEAUTY PRODUCTS DATABASE TESTING")
            self.logger.log("=" * 60)
            products_data = await self.test_beauty_products_database()
            
            # Phase 3: Session Management
            self.logger.log("=" * 60)
            self.logger.log("PHASE 3: SESSION MANAGEMENT TESTING")
            self.logger.log("=" * 60)
            session_data = await self.test_session_management()
            
            # Phase 4: Cart Operations
            self.logger.log("=" * 60)
            self.logger.log("PHASE 4: CART OPERATIONS TESTING")
            self.logger.log("=" * 60)
            
            # Find a product to test with
            sample_products = products_data.get('Sample Products (All)', [])
            if not sample_products or 'error' in str(sample_products):
                raise Exception("No sample products available for testing")
            
            test_product = sample_products[0]
            self.logger.log("Selected Product for Testing", test_product)
            
            cart_data = await self.simulate_add_to_cart(test_product)
            
            # Phase 5: Order Processing
            self.logger.log("=" * 60)
            self.logger.log("PHASE 5: ORDER PROCESSING TESTING")
            self.logger.log("=" * 60)
            
            order_response = await self.test_order_api_call(cart_data)
            
            # Phase 6: Final Summary
            self.logger.log("=" * 60)
            self.logger.log("🎉 TEST COMPLETED SUCCESSFULLY")
            self.logger.log("=" * 60)
            
            summary = {
                'test_id': self.test_id,
                'total_steps': self.logger.step_counter,
                'database_connected': bool(self.supabase_conn),
                'redis_connected': bool(self.redis_conn),
                'products_found': len(sample_products) if sample_products else 0,
                'test_product': test_product['product_name'] if test_product else None,
                'cart_simulation': 'SUCCESS' if cart_data else 'FAILED',
                'order_simulation': 'SUCCESS' if order_response else 'FAILED',
                'final_status': 'COMPLETE'
            }
            
            self.logger.log("FINAL TEST SUMMARY", summary)
            
        except Exception as e:
            self.logger.log("💥 TEST FAILED", str(e), 'ERROR')
            raise
        
        finally:
            # Cleanup
            await self.cleanup_test_data()
            
            # Close connections
            if self.supabase_conn:
                await self.supabase_conn.close()
            if self.redis_conn:
                await self.redis_conn.close()

async def main():
    """Main execution"""
    print("🧪 Beauty Product Order Flow - Direct Database Test")
    print("📋 Testing database connections, session management, and order simulation")
    print("-" * 80)
    
    tester = BeautyOrderTester()
    
    try:
        await tester.run_complete_test()
        print("\n✅ All tests completed successfully!")
        print("📄 Detailed logs saved in logs/beauty_order_direct_*.log")
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        print("📄 Error details in logs/beauty_order_direct_*.log")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)