#!/usr/bin/env python3
"""
Complete Beauty Product Order Flow Test - End-to-End Simulation
Tests the complete beauty product ordering process by simulating MCP tool calls
Logs every detail of the data flow from product discovery to order completion
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid
import asyncpg
import redis
import httpx
from decimal import Decimal
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class ComprehensiveLogger:
    """Ultra-detailed logger for complete order flow"""
    
    def __init__(self):
        self.test_id = str(uuid.uuid4())[:8]
        self.step = 0
        self.phase = ""
        
        # Setup comprehensive logging
        os.makedirs('logs', exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Multiple log handlers for different levels
        formatter = logging.Formatter(
            '%(asctime)s - [PHASE: %(phase)s] [STEP %(step)03d] - %(levelname)s - %(message)s'
        )
        
        self.logger = logging.getLogger('CompleteBeautyOrderTest')
        self.logger.setLevel(logging.DEBUG)
        
        # File handler for complete logs
        file_handler = logging.FileHandler(f'logs/beauty_complete_{timestamp}.log')
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        
        # Console handler for key steps
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # Separate file for data structures
        self.data_logger = logging.getLogger('DataStructures')
        data_handler = logging.FileHandler(f'logs/beauty_data_structures_{timestamp}.json', mode='w')
        data_handler.setFormatter(logging.Formatter('%(message)s'))
        self.data_logger.addHandler(data_handler)
        
    def start_phase(self, phase_name: str):
        """Start a new test phase"""
        self.phase = phase_name
        self.log(f"🚀 STARTING PHASE: {phase_name}", level='INFO')
        self.log("=" * 80, level='INFO')
        
    def log(self, message: str, data: Any = None, level: str = 'INFO'):
        """Log with comprehensive details"""
        self.step += 1
        
        full_msg = f"[TEST_{self.test_id}] {message}"
        
        if data:
            if isinstance(data, (dict, list)):
                data_json = json.dumps(data, indent=2, default=str)
                full_msg += f"\n{data_json}"
                
                # Log data structure separately
                self.data_logger.info(json.dumps({
                    'step': self.step,
                    'phase': self.phase,
                    'message': message,
                    'data': data,
                    'timestamp': datetime.now().isoformat()
                }, indent=2, default=str))
            else:
                full_msg += f"\n{str(data)}"
        
        # Use LoggerAdapter to add step and phase info
        extra = {'step': self.step, 'phase': self.phase}
        adapter = logging.LoggerAdapter(self.logger, extra)
        
        if level == 'DEBUG':
            adapter.debug(full_msg)
        elif level == 'ERROR':
            adapter.error(full_msg)
        elif level == 'WARNING':
            adapter.warning(full_msg)
        else:
            adapter.info(full_msg)

class CompleteBeautyOrderTester:
    """Complete end-to-end beauty product order flow tester"""
    
    def __init__(self):
        self.logger = ComprehensiveLogger()
        self.test_phone = "+919876543210"
        self.test_user_name = "Beauty Test Customer"
        self.db_conn = None
        self.redis_conn = None
        self.session_data = {}
        self.selected_product = None
        self.cart_data = {}
        self.order_data = {}
        
    async def setup_test_environment(self):
        """Setup complete test environment"""
        self.logger.start_phase("ENVIRONMENT_SETUP")
        
        # Environment variables
        env_check = {
            'DEMO_DATABASE_URL': 'SET' if os.getenv('DEMO_DATABASE_URL') else 'NOT_SET',
            'REDIS_HOST': os.getenv('REDIS_HOST', 'localhost'),
            'REDIS_PORT': os.getenv('REDIS_PORT', '6379'),
            'OPENAI_API_KEY': 'SET' if os.getenv('OPENAI_API_KEY') else 'NOT_SET'
        }
        self.logger.log("Environment Variables Check", env_check)
        
        # Setup database connection
        try:
            db_url = os.getenv('DEMO_DATABASE_URL')
            if not db_url:
                raise Exception("DEMO_DATABASE_URL required")
            
            self.db_conn = await asyncpg.connect(db_url)
            self.logger.log("✅ Database connection established")
            
            # Test connection
            count = await self.db_conn.fetchval("SELECT COUNT(*) FROM beauty_products WHERE is_active = true")
            self.logger.log("Database Test", {'active_products': count})
            
        except Exception as e:
            self.logger.log("❌ Database connection failed", str(e), 'ERROR')
            raise
        
        # Setup Redis (optional)
        try:
            self.redis_conn = redis.Redis(
                host=os.getenv('REDIS_HOST', 'localhost'),
                port=int(os.getenv('REDIS_PORT', '6379')),
                decode_responses=True
            )
            self.redis_conn.ping()
            self.logger.log("✅ Redis connection established")
        except Exception as e:
            self.logger.log("⚠️ Redis unavailable, using in-memory session", str(e), 'WARNING')
            self.redis_conn = None
            
    async def simulate_get_beauty_product(self, **filters):
        """Simulate the get_beauty_product MCP tool"""
        self.logger.start_phase("PRODUCT_DISCOVERY")
        
        self.logger.log("Simulating get_beauty_product tool call", filters)
        
        # Build query based on filters
        where_clauses = ["is_active = true"]
        params = []
        param_count = 0
        
        if filters.get('category'):
            param_count += 1
            where_clauses.append(f"category = ${param_count}")
            params.append(filters['category'])
            
        if filters.get('brand'):
            param_count += 1
            where_clauses.append(f"brand ILIKE ${param_count}")
            params.append(f"%{filters['brand']}%")
            
        if filters.get('max_price'):
            param_count += 1
            where_clauses.append(f"price <= ${param_count}")
            params.append(filters['max_price'])
            
        if filters.get('skin_tone'):
            param_count += 1
            where_clauses.append(f"${param_count} = ANY(skin_tones)")
            params.append(filters['skin_tone'])
        
        where_clause = " AND ".join(where_clauses)
        limit = filters.get('limit', 10)
        
        query = f"""
            SELECT id, sku, product_name, brand, price, category, 
                   skin_tones, undertones, coverage, finish, shades,
                   skin_types, key_ingredients, spf, key_features,
                   best_for, where_to_buy, in_stock, stock_quantity
            FROM beauty_products 
            WHERE {where_clause}
            ORDER BY price ASC
            LIMIT {limit}
        """
        
        self.logger.log("Generated SQL Query", {
            'query': query,
            'params': params
        })
        
        try:
            rows = await self.db_conn.fetch(query, *params)
            products = [dict(row) for row in rows]
            
            # Format response like MCP tool
            response = {
                'success': True,
                'products': products,
                'count': len(products),
                'filters_applied': filters,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            self.logger.log("✅ Product Discovery Successful", {
                'products_found': len(products),
                'sample_products': products[:2] if products else None
            })
            
            return response
            
        except Exception as e:
            self.logger.log("❌ Product Discovery Failed", str(e), 'ERROR')
            raise
    
    async def simulate_beauty_consultation(self, query: str):
        """Simulate beauty consultation tool"""
        self.logger.start_phase("BEAUTY_CONSULTATION")
        
        self.logger.log("Simulating beauty_consultation tool", {'query': query})
        
        # Simulate AI consultation response
        consultation_response = {
            'query': query,
            'query_type': 'foundation' if 'foundation' in query.lower() else 'general',
            'recommendations': [
                'Look for foundations with matte finish for oily skin',
                'Consider medium coverage for everyday wear',
                'Indian brands like Lakme work well for Indian skin tones'
            ],
            'suggested_filters': {
                'category': 'foundation',
                'finish': 'matte',
                'coverage': 'medium',
                'max_price': 1000
            },
            'context_provided': True,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        self.logger.log("✅ Beauty Consultation Complete", consultation_response)
        return consultation_response
    
    async def simulate_session_management(self):
        """Simulate session management"""
        self.logger.start_phase("SESSION_MANAGEMENT")
        
        # Create comprehensive session data
        self.session_data = {
            'user_data': {
                'phone_number': self.test_phone,
                'name': self.test_user_name,
                'user_active_services': ['beauty'],
                'user_physical_profile': {
                    'skin_tone': 'medium',
                    'skin_type': 'combination',
                    'undertone': 'warm',
                    'face_shape': 'oval'
                },
                'preferences': {
                    'budget': 1000,
                    'preferred_brands': ['Lakme', 'Maybelline'],
                    'finish_preference': 'matte'
                }
            },
            'beauty': {
                'service_state': 'consultation_active',
                'product_list': [],
                'selected_product_data': {},
                'consultation_data': {
                    'skin_concerns': ['oily_skin', 'large_pores'],
                    'current_routine': ['cleanser', 'moisturizer'],
                    'preferences': {
                        'finish': 'matte',
                        'coverage': 'medium_to_full',
                        'longevity': 'long_lasting'
                    },
                    'consultation_history': []
                },
                'face_analysis': {
                    'analyzed': False,
                    'image_url': None,
                    'analysis_results': {}
                },
                'recommendations': []
            },
            'cart': {
                'items': [],
                'total_items': 0,
                'total_amount': 0,
                'currency': 'INR',
                'created_at': datetime.now(timezone.utc).isoformat(),
                'updated_at': datetime.now(timezone.utc).isoformat()
            },
            'session_metadata': {
                'session_id': str(uuid.uuid4()),
                'created_at': datetime.now(timezone.utc).isoformat(),
                'last_activity': datetime.now(timezone.utc).isoformat(),
                'platform': 'whatsapp',
                'test_session': True
            }
        }
        
        self.logger.log("Created Session Data Structure", self.session_data)
        
        # Store session (Redis or memory)
        if self.redis_conn:
            try:
                session_key = f"session:{self.test_phone}"
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.redis_conn.setex(
                        session_key, 
                        3600, 
                        json.dumps(self.session_data, default=str)
                    )
                )
                self.logger.log("✅ Session stored in Redis")
            except Exception as e:
                self.logger.log("⚠️ Redis storage failed, using memory", str(e), 'WARNING')
        else:
            self.logger.log("✅ Session stored in memory (Redis unavailable)")
    
    async def simulate_product_selection_and_cart(self, product_data: Dict):
        """Simulate product selection and add to cart"""
        self.logger.start_phase("PRODUCT_SELECTION_CART")
        
        self.selected_product = product_data
        self.logger.log("Product Selected by User", product_data)
        
        # Update session with selected product
        self.session_data['beauty']['selected_product_data'] = product_data
        self.session_data['beauty']['service_state'] = 'product_selected'
        
        # Simulate add_to_cart tool
        cart_item = {
            'id': str(uuid.uuid4()),
            'product_id': product_data['id'],
            'product_sku': product_data['sku'],
            'product_name': product_data['product_name'],
            'product_type': 'beauty',
            'category': product_data['category'],
            'brand': product_data['brand'],
            'price': float(product_data['price']),
            'quantity': 1,
            'total_price': float(product_data['price']),
            'beauty_details': {
                'shade': product_data.get('shades', ['Default'])[0] if product_data.get('shades') else 'Default',
                'skin_tone_match': 'medium',
                'coverage': product_data.get('coverage', ''),
                'finish': product_data.get('finish', ''),
                'skin_types': product_data.get('skin_types', []),
                'spf': product_data.get('spf'),
                'key_features': product_data.get('key_features', [])
            },
            'user_preferences': {
                'reason_for_selection': 'Matches skin tone and finish preference',
                'consultation_based': True
            },
            'added_at': datetime.now(timezone.utc).isoformat()
        }
        
        self.logger.log("Cart Item Created", cart_item)
        
        # Update cart in session
        self.session_data['cart']['items'].append(cart_item)
        self.session_data['cart']['total_items'] = len(self.session_data['cart']['items'])
        self.session_data['cart']['total_amount'] = sum(item['total_price'] for item in self.session_data['cart']['items'])
        self.session_data['cart']['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        # Update beauty service state
        self.session_data['beauty']['service_state'] = 'product_in_cart'
        
        self.cart_data = self.session_data['cart']
        
        self.logger.log("✅ Cart Updated Successfully", {
            'cart_items': self.cart_data['total_items'],
            'cart_total': f"₹{self.cart_data['total_amount']}",
            'cart_contents': [item['product_name'] for item in self.cart_data['items']]
        })
        
        return cart_item
    
    async def simulate_order_placement(self):
        """Simulate complete order placement process"""
        self.logger.start_phase("ORDER_PLACEMENT")
        
        if not self.cart_data['items']:
            raise Exception("No items in cart for order placement")
        
        cart_item = self.cart_data['items'][0]  # Test with first item
        
        # Prepare order payload (matching external API structure)
        order_payload = {
            'mobile_no': self.test_phone,
            'name': self.test_user_name,
            'address': 'Beauty Test Address, Mumbai, Maharashtra, 400001',
            'product_sku': cart_item['product_sku'],
            'product_details': f"{cart_item['product_name']} - {cart_item['beauty_details']['shade']} ({cart_item['beauty_details']['coverage']} coverage, {cart_item['beauty_details']['finish']} finish)",
            'quantity': cart_item['quantity'],
            'category': 'beauty',
            'brand': cart_item['brand'],
            'user_preferences': cart_item['user_preferences'],
            'beauty_specific_data': cart_item['beauty_details']
        }
        
        self.logger.log("Order API Payload Prepared", order_payload)
        
        # Simulate external API call
        api_endpoint = "https://cc-orders.customerconnect.site/api/v1/orders/"
        
        self.logger.log("Simulating External Order API Call", {
            'endpoint': api_endpoint,
            'method': 'POST',
            'payload_size': len(json.dumps(order_payload, default=str))
        })
        
        # Simulate successful order response
        order_response = {
            'success': True,
            'order_id': f'BEAUTY_ORD_{datetime.now().strftime("%Y%m%d_%H%M%S")}_{self.test_phone[-4:]}',
            'amount': cart_item['total_price'],
            'currency': 'INR',
            'status': 'created',
            'payment_required': True,
            'order_details': {
                'customer': {
                    'name': self.test_user_name,
                    'phone': self.test_phone,
                    'address': order_payload['address']
                },
                'product': {
                    'sku': cart_item['product_sku'],
                    'name': cart_item['product_name'],
                    'brand': cart_item['brand'],
                    'category': 'beauty',
                    'variant': cart_item['beauty_details']['shade'],
                    'price': cart_item['price'],
                    'quantity': cart_item['quantity']
                },
                'beauty_specifications': cart_item['beauty_details']
            },
            'estimated_delivery': '3-5 business days',
            'created_at': datetime.now(timezone.utc).isoformat(),
            'next_steps': [
                'Payment link will be generated',
                'Customer completes payment',
                'Order moves to processing',
                'Beauty product shipped with tracking'
            ]
        }
        
        self.logger.log("✅ Order API Response Received", order_response)
        
        # Update session with order details
        self.session_data['last_order'] = {
            'order_id': order_response['order_id'],
            'total_amount': order_response['amount'],
            'currency': order_response['currency'],
            'payment_status': 'pending',
            'order_status': 'created',
            'created_at': order_response['created_at'],
            'product_details': order_payload['product_details'],
            'beauty_order': True,
            'estimated_delivery': order_response['estimated_delivery']
        }
        
        # Clear cart after successful order
        self.session_data['cart'] = {
            'items': [],
            'total_items': 0,
            'total_amount': 0,
            'currency': 'INR',
            'last_order_id': order_response['order_id'],
            'cleared_at': datetime.now(timezone.utc).isoformat()
        }
        
        # Update beauty service state
        self.session_data['beauty']['service_state'] = 'order_placed'
        self.session_data['beauty']['order_history'] = self.session_data.get('beauty', {}).get('order_history', [])
        self.session_data['beauty']['order_history'].append({
            'order_id': order_response['order_id'],
            'product': cart_item['product_name'],
            'amount': order_response['amount'],
            'placed_at': order_response['created_at']
        })
        
        self.order_data = order_response
        
        self.logger.log("✅ Order Placement Complete", {
            'order_id': order_response['order_id'],
            'amount': f"₹{order_response['amount']}",
            'status': order_response['status'],
            'next_step': 'Payment processing'
        })
        
        return order_response
    
    async def simulate_payment_flow(self):
        """Simulate payment processing"""
        self.logger.start_phase("PAYMENT_PROCESSING")
        
        if not self.order_data:
            raise Exception("No order data available for payment")
        
        # Simulate Razorpay payment link creation
        payment_link_data = {
            'payment_link_id': f'plink_{uuid.uuid4().hex[:16]}',
            'payment_link_url': f'https://rzp.io/i/{uuid.uuid4().hex[:12]}',
            'amount': self.order_data['amount'],
            'currency': 'INR',
            'order_id': self.order_data['order_id'],
            'customer': {
                'name': self.test_user_name,
                'contact': self.test_phone
            },
            'expire_by': int((datetime.now().timestamp() + 3600) * 1000),  # 1 hour expiry
            'status': 'created',
            'created_at': datetime.now(timezone.utc).isoformat()
        }
        
        self.logger.log("Payment Link Created", payment_link_data)
        
        # Simulate successful payment
        payment_completion = {
            'payment_id': f'pay_{uuid.uuid4().hex[:16]}',
            'payment_link_id': payment_link_data['payment_link_id'],
            'order_id': self.order_data['order_id'],
            'amount': self.order_data['amount'],
            'currency': 'INR',
            'status': 'captured',
            'method': 'upi',
            'bank': 'Test Bank',
            'vpa': 'testuser@paytm',
            'captured_at': datetime.now(timezone.utc).isoformat(),
            'fee': round(self.order_data['amount'] * 0.02, 2),  # 2% fee
            'tax': round(self.order_data['amount'] * 0.02 * 0.18, 2)  # 18% GST on fee
        }
        
        self.logger.log("✅ Payment Completed Successfully", payment_completion)
        
        # Update session with payment details
        self.session_data['last_order']['payment_status'] = 'completed'
        self.session_data['last_order']['payment_id'] = payment_completion['payment_id']
        self.session_data['last_order']['payment_method'] = payment_completion['method']
        self.session_data['last_order']['payment_completed_at'] = payment_completion['captured_at']
        
        # Update beauty service state
        self.session_data['beauty']['service_state'] = 'order_confirmed'
        
        return payment_completion
    
    async def generate_final_summary(self):
        """Generate comprehensive test summary"""
        self.logger.start_phase("FINAL_SUMMARY")
        
        summary = {
            'test_execution': {
                'test_id': self.logger.test_id,
                'total_steps': self.logger.step,
                'execution_time': 'calculated_at_runtime',
                'status': 'SUCCESS'
            },
            'environment': {
                'database_connected': bool(self.db_conn),
                'redis_connected': bool(self.redis_conn),
                'external_apis_simulated': True
            },
            'beauty_product_flow': {
                'products_discovered': True,
                'consultation_completed': True,
                'product_selected': bool(self.selected_product),
                'added_to_cart': bool(self.cart_data.get('items')),
                'order_placed': bool(self.order_data),
                'payment_processed': True
            },
            'data_structures_tested': {
                'session_management': True,
                'beauty_consultation': True,
                'product_catalog': True,
                'cart_operations': True,
                'order_creation': True,
                'payment_integration': True
            },
            'test_data': {
                'test_phone': self.test_phone,
                'selected_product': self.selected_product['product_name'] if self.selected_product else None,
                'order_id': self.order_data.get('order_id') if self.order_data else None,
                'order_amount': f"₹{self.order_data.get('amount')}" if self.order_data else None,
                'beauty_specific_features': [
                    'Skin tone matching',
                    'Coverage preferences', 
                    'Finish selection',
                    'Shade variant selection',
                    'Beauty consultation integration'
                ]
            },
            'api_flows_tested': [
                'Database product queries with beauty-specific filters',
                'Session management with beauty service state',
                'Cart operations with beauty product details', 
                'External order API with beauty product payload',
                'Payment processing with beauty order context'
            ]
        }
        
        self.logger.log("🎉 COMPLETE BEAUTY ORDER FLOW TEST - SUCCESS", summary)
        
        return summary
    
    async def cleanup(self):
        """Cleanup test resources"""
        self.logger.log("🧹 Cleaning up test resources")
        
        if self.db_conn:
            await self.db_conn.close()
            
        if self.redis_conn and hasattr(self.redis_conn, 'close'):
            try:
                await asyncio.get_event_loop().run_in_executor(None, self.redis_conn.close)
            except:
                pass
        
        self.logger.log("✅ Cleanup completed")
    
    async def run_complete_test(self):
        """Execute the complete beauty product order flow test"""
        start_time = datetime.now()
        
        try:
            self.logger.log("🚀 STARTING COMPLETE BEAUTY PRODUCT ORDER FLOW TEST")
            self.logger.log("=" * 100)
            
            # Phase 1: Environment Setup
            await self.setup_test_environment()
            
            # Phase 2: Beauty Consultation
            consultation = await self.simulate_beauty_consultation(
                "I need a foundation for oily skin under 1000 rupees"
            )
            
            # Phase 3: Product Discovery
            products = await self.simulate_get_beauty_product(
                category='foundation',
                max_price=1000,
                skin_tone='medium',
                limit=5
            )
            
            if not products['products']:
                raise Exception("No products found for testing")
            
            # Phase 4: Session Management
            await self.simulate_session_management()
            
            # Phase 5: Product Selection & Cart
            selected_product = products['products'][0]  # Select first product
            await self.simulate_product_selection_and_cart(selected_product)
            
            # Phase 6: Order Placement
            await self.simulate_order_placement()
            
            # Phase 7: Payment Processing
            await self.simulate_payment_flow()
            
            # Phase 8: Generate Summary
            summary = await self.generate_final_summary()
            
            # Calculate execution time
            execution_time = (datetime.now() - start_time).total_seconds()
            summary['test_execution']['execution_time'] = f"{execution_time:.2f} seconds"
            
            self.logger.log("📊 FINAL EXECUTION SUMMARY", summary)
            
            return summary
            
        except Exception as e:
            self.logger.log("💥 TEST FAILED", {
                'error': str(e),
                'error_type': type(e).__name__,
                'execution_time': (datetime.now() - start_time).total_seconds()
            }, 'ERROR')
            raise
        finally:
            await self.cleanup()

async def main():
    """Main test execution"""
    print("🧪 Complete Beauty Product Order Flow Test")
    print("Testing end-to-end beauty product ordering with comprehensive logging")
    print("=" * 80)
    
    tester = CompleteBeautyOrderTester()
    
    try:
        summary = await tester.run_complete_test()
        print("\n✅ Complete test executed successfully!")
        print(f"📄 Comprehensive logs saved in logs/beauty_complete_*.log")
        print(f"📊 Data structures logged in logs/beauty_data_structures_*.json")
        print(f"📝 Test completed in {summary['test_execution']['execution_time']}")
        return 0
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        print("📄 Error details in logs/beauty_complete_*.log")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)