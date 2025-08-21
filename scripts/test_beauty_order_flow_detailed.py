#!/usr/bin/env python3
"""
Comprehensive Beauty Product Order Flow Test with Detailed Logging
Tests the complete beauty product ordering process with real Supabase data
Logs every step, data structure, and API call in detail
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from typing import Dict, Any
import uuid

# Add src to path
sys.path.append('/mnt/c/Users/shiva/Desktop/Coustomer connect/clothing-tryon-bot/src')

from mcp import clothing_tryon_server
from core.session_manager import SessionManager
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class DetailedLogger:
    """Custom logger for detailed data flow tracking"""
    
    def __init__(self):
        self.setup_logging()
        self.test_id = str(uuid.uuid4())[:8]
        self.step_counter = 0
        
    def setup_logging(self):
        # Create logs directory if it doesn't exist
        os.makedirs('logs', exist_ok=True)
        
        # Setup detailed logging
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = f'logs/beauty_order_test_{timestamp}.log'
        
        logging.basicConfig(
            level=logging.DEBUG,
            format='%(asctime)s - %(levelname)s - [STEP %(step)s] - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        # Create custom logger with step tracking
        self.logger = logging.getLogger('BeautyOrderTest')
        
    def log_step(self, step_name: str, data: Any = None, level: str = 'INFO'):
        """Log a step with detailed data"""
        self.step_counter += 1
        
        message = f"[TEST_ID: {self.test_id}] {step_name}"
        if data:
            message += f"\nDATA: {json.dumps(data, indent=2, default=str)}"
            
        # Add step number to extra
        extra = {'step': self.step_counter}
        
        if level == 'DEBUG':
            self.logger.debug(message, extra=extra)
        elif level == 'ERROR':
            self.logger.error(message, extra=extra)
        elif level == 'WARNING':
            self.logger.warning(message, extra=extra)
        else:
            self.logger.info(message, extra=extra)
    
    def log_api_call(self, endpoint: str, method: str, headers: Dict = None, 
                    payload: Any = None, response: Any = None):
        """Log detailed API call information"""
        api_data = {
            'endpoint': endpoint,
            'method': method,
            'headers': headers or {},
            'payload': payload,
            'response': response,
            'timestamp': datetime.now().isoformat()
        }
        self.log_step(f"API CALL: {method} {endpoint}", api_data)
    
    def log_database_query(self, query_type: str, table: str, filters: Dict = None, 
                          result_count: int = None, sample_data: Any = None):
        """Log database query details"""
        db_data = {
            'query_type': query_type,
            'table': table,
            'filters': filters or {},
            'result_count': result_count,
            'sample_data': sample_data,
            'timestamp': datetime.now().isoformat()
        }
        self.log_step(f"DATABASE QUERY: {query_type} on {table}", db_data)

class BeautyOrderTester:
    """Comprehensive beauty product order flow tester"""
    
    def __init__(self):
        self.logger = DetailedLogger()
        self.session_manager = SessionManager()
        self.test_phone = "+919876543210"
        self.test_session_data = {}
        
    async def initialize_test_environment(self):
        """Initialize test environment with logging"""
        self.logger.log_step("INITIALIZING TEST ENVIRONMENT")
        
        # Log environment variables (without sensitive data)
        env_data = {
            'SUPABASE_URL': os.getenv('SUPABASE_URL', 'NOT_SET')[:50] + '...',
            'SUPABASE_KEY': 'SET' if os.getenv('SUPABASE_KEY') else 'NOT_SET',
            'MONGODB_URI': 'SET' if os.getenv('MONGODB_URI') else 'NOT_SET',
            'REDIS_HOST': os.getenv('REDIS_HOST', 'localhost'),
            'REDIS_PORT': os.getenv('REDIS_PORT', '6379'),
        }
        self.logger.log_step("Environment Variables Check", env_data)
        
        # Initialize session for test user
        await self.setup_test_session()
        
    async def setup_test_session(self):
        """Setup test session with beauty service active"""
        self.logger.log_step("SETTING UP TEST SESSION", {'phone': self.test_phone})
        
        # Create initial session data
        initial_session = {
            'user_data': {
                'phone_number': self.test_phone,
                'name': 'Test Beauty User',
                'user_active_services': ['beauty'],  # Beauty service active
                'user_physical_profile': {
                    'skin_tone': 'medium',
                    'skin_type': 'combination'
                }
            },
            'beauty': {
                'service_state': 'initial',
                'product_list': [],
                'selected_product_data': {},
                'consultation_data': {
                    'skin_concerns': ['acne', 'dark_spots'],
                    'preferences': {'finish': 'matte', 'coverage': 'full'}
                },
                'face_analysis': {},
                'recommendations': []
            },
            'cart': {
                'items': [],
                'total_items': 0,
                'total_amount': 0
            }
        }
        
        self.logger.log_step("Initial Session Data Structure", initial_session)
        
        # Store session in Redis
        try:
            await self.session_manager.update_session(self.test_phone, initial_session)
            self.logger.log_step("Session stored in Redis successfully")
        except Exception as e:
            self.logger.log_step("Session storage failed", {'error': str(e)}, 'ERROR')
            raise
        
        self.test_session_data = initial_session
        
    async def test_get_beauty_products(self):
        """Test fetching beauty products from Supabase with detailed logging"""
        self.logger.log_step("TESTING get_beauty_product TOOL")
        
        # Test different parameter combinations
        test_cases = [
            {
                'name': 'All Products (No Filters)',
                'params': {'limit': 10}
            },
            {
                'name': 'Foundation Products Only',
                'params': {'category': 'foundation', 'limit': 5}
            },
            {
                'name': 'Budget Foundation (Under ₹1000)',
                'params': {'category': 'foundation', 'max_price': 1000, 'limit': 5}
            },
            {
                'name': 'Medium Skin Tone Products',
                'params': {'skin_tone': 'medium', 'limit': 5}
            },
            {
                'name': 'Lakme Brand Products',
                'params': {'brand': 'Lakme', 'limit': 5}
            }
        ]
        
        results = {}
        
        for test_case in test_cases:
            self.logger.log_step(f"Testing: {test_case['name']}", test_case['params'])
            
            try:
                # Call the MCP tool
                result = await clothing_tryon_server.get_beauty_product(**test_case['params'])
                
                # Log detailed results
                self.logger.log_database_query(
                    query_type='SELECT',
                    table='beauty_products',
                    filters=test_case['params'],
                    result_count=len(result.get('products', [])),
                    sample_data=result.get('products', [])[:2] if result.get('products') else None
                )
                
                results[test_case['name']] = result
                
                # Log success
                self.logger.log_step(f"✅ {test_case['name']} - SUCCESS", {
                    'products_found': len(result.get('products', [])),
                    'total_available': result.get('total_count', 0),
                    'sample_product': result.get('products', [{}])[0] if result.get('products') else None
                })
                
            except Exception as e:
                self.logger.log_step(f"❌ {test_case['name']} - FAILED", {'error': str(e)}, 'ERROR')
                results[test_case['name']] = {'error': str(e)}
        
        return results
        
    async def test_beauty_consultation(self):
        """Test beauty consultation tool with detailed logging"""
        self.logger.log_step("TESTING beauty_consultation TOOL")
        
        consultation_queries = [
            "I need foundation for oily skin",
            "Recommend lipstick for medium skin tone",
            "What skincare routine for acne prone skin?",
            "Best foundation under 800 rupees"
        ]
        
        consultation_results = {}
        
        for query in consultation_queries:
            self.logger.log_step(f"Testing consultation query: {query}")
            
            try:
                result = await clothing_tryon_server.beauty_consultation(
                    phone_number=self.test_phone,
                    query=query
                )
                
                consultation_results[query] = result
                
                self.logger.log_step(f"✅ Consultation Query SUCCESS", {
                    'query': query,
                    'response_length': len(str(result)),
                    'context_provided': 'context' in result,
                    'recommendations': result.get('recommendations', [])[:2]
                })
                
            except Exception as e:
                self.logger.log_step(f"❌ Consultation Query FAILED", {
                    'query': query,
                    'error': str(e)
                }, 'ERROR')
        
        return consultation_results
        
    async def test_add_to_cart(self, product_data: Dict):
        """Test adding beauty product to cart with detailed logging"""
        self.logger.log_step("TESTING add_to_cart TOOL", {'product': product_data})
        
        try:
            # Call add_to_cart tool
            result = await clothing_tryon_server.add_to_cart(
                phone_number=self.test_phone,
                product_id=product_data['id'],
                product_sku=product_data['sku'],
                product_name=product_data['product_name'],
                price=product_data['price'],
                quantity=1,
                product_type='beauty',
                category=product_data['category'],
                brand=product_data.get('brand', ''),
                additional_details={
                    'shade': product_data.get('shades', ['Default'])[0] if product_data.get('shades') else 'Default',
                    'skin_tone': 'medium',
                    'coverage': product_data.get('coverage', ''),
                    'finish': product_data.get('finish', '')
                }
            )
            
            self.logger.log_step("✅ ADD TO CART SUCCESS", result)
            
            # Get updated session to verify cart contents
            updated_session = await self.session_manager.get_session(self.test_phone)
            
            self.logger.log_step("Updated Session After Cart Addition", {
                'cart_items': updated_session.get('cart', {}).get('items', []),
                'total_amount': updated_session.get('cart', {}).get('total_amount', 0),
                'total_items': updated_session.get('cart', {}).get('total_items', 0)
            })
            
            return result
            
        except Exception as e:
            self.logger.log_step("❌ ADD TO CART FAILED", {'error': str(e)}, 'ERROR')
            raise
            
    async def test_place_order(self):
        """Test placing order for beauty product with detailed logging"""
        self.logger.log_step("TESTING place_order TOOL")
        
        try:
            # Call place_order tool
            result = await clothing_tryon_server.place_order(
                phone_number=self.test_phone
            )
            
            # Log the API call details (this will be captured by the tool)
            self.logger.log_step("✅ PLACE ORDER SUCCESS", result)
            
            # Get session to see order details
            session_after_order = await self.session_manager.get_session(self.test_phone)
            
            self.logger.log_step("Session After Order Placement", {
                'last_order': session_after_order.get('last_order', {}),
                'cart_cleared': len(session_after_order.get('cart', {}).get('items', [])) == 0
            })
            
            return result
            
        except Exception as e:
            self.logger.log_step("❌ PLACE ORDER FAILED", {'error': str(e)}, 'ERROR')
            raise
            
    async def run_complete_test(self):
        """Run the complete beauty product order flow test"""
        self.logger.log_step("🚀 STARTING COMPLETE BEAUTY PRODUCT ORDER FLOW TEST")
        
        try:
            # Step 1: Initialize environment
            await self.initialize_test_environment()
            
            # Step 2: Test beauty product fetching
            self.logger.log_step("=" * 60)
            self.logger.log_step("PHASE 1: PRODUCT DISCOVERY")
            self.logger.log_step("=" * 60)
            
            product_results = await self.test_get_beauty_products()
            
            # Step 3: Test beauty consultation
            self.logger.log_step("=" * 60)
            self.logger.log_step("PHASE 2: BEAUTY CONSULTATION")
            self.logger.log_step("=" * 60)
            
            consultation_results = await self.test_beauty_consultation()
            
            # Step 4: Select a product for ordering (use first available product)
            self.logger.log_step("=" * 60)
            self.logger.log_step("PHASE 3: PRODUCT SELECTION & CART")
            self.logger.log_step("=" * 60)
            
            selected_product = None
            for test_name, result in product_results.items():
                if 'products' in result and result['products']:
                    selected_product = result['products'][0]
                    self.logger.log_step("Selected Product for Order Test", selected_product)
                    break
            
            if not selected_product:
                raise Exception("No beauty products found in database for testing")
            
            # Step 5: Test adding to cart
            cart_result = await self.test_add_to_cart(selected_product)
            
            # Step 6: Test placing order
            self.logger.log_step("=" * 60)
            self.logger.log_step("PHASE 4: ORDER PLACEMENT")
            self.logger.log_step("=" * 60)
            
            order_result = await self.test_place_order()
            
            # Step 7: Final summary
            self.logger.log_step("=" * 60)
            self.logger.log_step("🎉 TEST COMPLETED SUCCESSFULLY")
            self.logger.log_step("=" * 60)
            
            summary = {
                'test_id': self.test_id,
                'total_steps': self.step_counter,
                'product_tests': len(product_results),
                'consultation_tests': len(consultation_results),
                'selected_product': selected_product['product_name'],
                'order_placed': order_result.get('success', False),
                'final_status': 'SUCCESS'
            }
            
            self.logger.log_step("FINAL SUMMARY", summary)
            
        except Exception as e:
            self.logger.log_step("💥 TEST FAILED", {'error': str(e)}, 'ERROR')
            raise

async def main():
    """Main test execution"""
    print("🧪 Starting Beauty Product Order Flow Test with Detailed Logging")
    print("📋 This test will log every detail of the beauty product ordering process")
    print("-" * 80)
    
    tester = BeautyOrderTester()
    
    try:
        await tester.run_complete_test()
        print("\n✅ All tests completed successfully!")
        print(f"📄 Detailed logs saved in logs/beauty_order_test_*.log")
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        print(f"📄 Error details in logs/beauty_order_test_*.log")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)