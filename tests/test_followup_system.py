"""
Comprehensive test suite for the follow-up messaging system
"""
import pytest
import asyncio
from datetime import datetime, timezone, timedelta
import os
import sys
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.followup_service import FollowUpService
from src.services.followup_scheduler import FollowUpScheduler
from src.templates.followup_messages import FollowUpMessageTemplates


class TestFollowUpService:
    """Test cases for FollowUpService"""
    
    @pytest.fixture
    async def service(self):
        """Create a test service instance"""
        service = FollowUpService()
        # Mock MongoDB connection
        service.client = MagicMock()
        service.db = MagicMock()
        service.collection = MagicMock()
        return service
        
    @pytest.mark.asyncio
    async def test_create_cart_event(self, service):
        """Test creating a cart abandonment event"""
        # Mock data
        user_phone = "+919999999999"
        product = {
            "sku": "TEST001",
            "name": "Test Product",
            "price": 999,
            "size": "M",
            "color": "Blue",
            "category": "tshirt"
        }
        cart_data = {
            "cart_item_id": "cart-123",
            "quantity": 2,
            "total_value": 1998,
            "total_items": 2
        }
        
        # Mock insert_one to return success
        service.collection.insert_one = asyncio.coroutine(lambda x: MagicMock(inserted_id="test_id"))
        
        # Create event
        event = await service.create_cart_event(user_phone, product, cart_data)
        
        # Assertions
        assert event["user_phone"] == user_phone
        assert event["event_type"] == "cart_item_added"
        assert event["event_data"]["product"]["sku"] == "TEST001"
        assert event["status"] == "active"
        assert len(event["followup_config"]["schedule"]) == 3
        assert event["next_message_due"] is not None
        
    @pytest.mark.asyncio
    async def test_create_order_event(self, service):
        """Test creating an order review event"""
        # Mock data
        user_phone = "+919999999999"
        order_data = {
            "order_id": "ORD-123",
            "items": [{
                "sku": "TEST001",
                "name": "Test Product",
                "price": 999,
                "quantity": 1
            }],
            "total_amount": 999
        }
        
        # Mock insert_one
        service.collection.insert_one = asyncio.coroutine(lambda x: MagicMock(inserted_id="test_id"))
        
        # Create event
        event = await service.create_order_event(user_phone, order_data)
        
        # Assertions
        assert event["user_phone"] == user_phone
        assert event["event_type"] == "order_placed"
        assert event["event_data"]["order_id"] == "ORD-123"
        assert event["status"] == "active"
        assert len(event["followup_config"]["schedule"]) == 3
        
    @pytest.mark.asyncio
    async def test_get_due_events(self, service):
        """Test retrieving due events"""
        # Mock events
        mock_events = [
            {"event_id": "1", "status": "active", "next_message_due": datetime.now(timezone.utc)},
            {"event_id": "2", "status": "active", "next_message_due": datetime.now(timezone.utc)}
        ]
        
        # Mock find and to_list
        mock_cursor = MagicMock()
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.to_list = asyncio.coroutine(lambda length: mock_events)
        service.collection.find.return_value = mock_cursor
        
        # Get events
        events = await service.get_due_events()
        
        # Assertions
        assert len(events) == 2
        assert events[0]["event_id"] == "1"
        
    @pytest.mark.asyncio
    async def test_mark_message_sent(self, service):
        """Test marking a message as sent"""
        event_id = "test-123"
        
        # Mock event
        mock_event = {
            "event_id": event_id,
            "messages_sent": [],
            "followup_config": {
                "schedule": [
                    {"delay_hours": 2, "template": "cart_gentle_reminder"},
                    {"delay_hours": 24, "template": "cart_urgency"}
                ]
            }
        }
        
        # Mock find_one and update_one
        service.collection.find_one = asyncio.coroutine(lambda x: mock_event)
        service.collection.update_one = asyncio.coroutine(lambda x, y: MagicMock(modified_count=1))
        
        # Mark message sent
        success = await service.mark_message_sent(event_id, {"template": "cart_gentle_reminder"})
        
        # Assertions
        assert success is True
        
    @pytest.mark.asyncio
    async def test_cancel_user_cart_events(self, service):
        """Test cancelling all cart events for a user"""
        user_phone = "+919999999999"
        
        # Mock update_many
        service.collection.update_many = asyncio.coroutine(
            lambda x, y: MagicMock(modified_count=3)
        )
        
        # Cancel events
        count = await service.cancel_user_cart_events(user_phone, "user_purchased")
        
        # Assertions
        assert count == 3
        
    @pytest.mark.asyncio
    async def test_check_quiet_hours(self, service):
        """Test quiet hours detection"""
        # Mock different times
        with patch('src.services.followup_service.datetime') as mock_datetime:
            # Test during quiet hours (11 PM UTC = 4:30 AM IST)
            mock_datetime.now.return_value.hour = 23
            assert await service.check_quiet_hours() is True
            
            # Test outside quiet hours (10 AM UTC = 3:30 PM IST)
            mock_datetime.now.return_value.hour = 10
            assert await service.check_quiet_hours() is False


class TestFollowUpScheduler:
    """Test cases for FollowUpScheduler"""
    
    @pytest.fixture
    async def scheduler(self):
        """Create a test scheduler instance"""
        scheduler = FollowUpScheduler()
        # Mock services
        scheduler.followup_service = MagicMock()
        scheduler.message_templates = MagicMock()
        return scheduler
        
    @pytest.mark.asyncio
    async def test_process_event_daily_limit(self, scheduler):
        """Test that daily message limit is enforced"""
        # Mock event
        event = {
            "event_id": "test-123",
            "user_phone": "+919999999999",
            "event_type": "cart_item_added",
            "messages_sent": []
        }
        
        # Mock user already received max messages
        scheduler.followup_service.get_user_message_count_today = asyncio.coroutine(
            lambda x: 1  # Already at limit
        )
        
        # Mock reschedule
        scheduler._reschedule_event = asyncio.coroutine(lambda x, hours: None)
        
        # Process event
        await scheduler.process_event(event)
        
        # Should reschedule for tomorrow
        scheduler._reschedule_event.assert_called_once()
        
    @pytest.mark.asyncio
    async def test_send_whatsapp_message(self, scheduler):
        """Test sending WhatsApp message"""
        phone_number = "+919999999999"
        message = "Test message"
        
        # Mock httpx response
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_client.return_value.__aenter__.return_value.post = asyncio.coroutine(
                lambda *args, **kwargs: mock_response
            )
            
            # Send message
            success = await scheduler._send_whatsapp_message(phone_number, message)
            
            # Assertions
            assert success is True
            
    @pytest.mark.asyncio
    async def test_handle_user_action_purchase(self, scheduler):
        """Test handling purchase completion"""
        phone_number = "+919999999999"
        
        # Mock cancel method
        scheduler.followup_service.cancel_user_cart_events = asyncio.coroutine(
            lambda x, reason: 2  # 2 events cancelled
        )
        
        # Handle action
        await scheduler.handle_user_action(phone_number, "purchase_completed")
        
        # Should call cancel method
        scheduler.followup_service.cancel_user_cart_events.assert_called_once()


class TestFollowUpMessageTemplates:
    """Test cases for message templates"""
    
    @pytest.fixture
    def templates(self):
        """Create templates instance"""
        return FollowUpMessageTemplates()
        
    def test_get_template(self, templates):
        """Test getting a template"""
        # Get cart reminder template
        template = templates.get_template("cart_item_added", "cart_gentle_reminder")
        
        # Assertions
        assert template is not None
        assert hasattr(template, 'safe_substitute')
        
    def test_render_template(self, templates):
        """Test rendering a template"""
        # Get template
        template = templates.get_template("cart_item_added", "cart_gentle_reminder")
        
        # Context
        context = {
            "user_name": "John",
            "product": {
                "name": "Blue T-Shirt",
                "price": 999,
                "color": "Blue",
                "size": "L"
            }
        }
        
        # Render
        message = templates.render_template(template, context)
        
        # Assertions
        assert "John" in message
        assert "Blue T-Shirt" in message
        assert len(message) > 0
        
    def test_calculate_discount(self, templates):
        """Test discount calculation"""
        context = {
            "product": {"price": 1000}
        }
        
        discount = templates._calculate_discount(context)
        
        # Should be 10% of price
        assert discount == 100
        
    def test_contextual_additions(self, templates):
        """Test adding contextual elements"""
        message = "Test message"
        context = {
            "user_location": "Delhi",
            "product": {
                "category": "tshirt",
                "stock": 3
            }
        }
        
        # Add context
        enhanced = templates._add_contextual_elements(message, context)
        
        # Assertions
        assert "Delhi" in enhanced
        assert "Only 3 left" in enhanced
        
    def test_call_to_action(self, templates):
        """Test adding call to action"""
        message = "Test message"
        context = {
            "template_name": "cart_gentle_reminder"
        }
        
        # Add CTA
        with_cta = templates._add_call_to_action(message, context)
        
        # Assertions
        assert "Reply 'CART'" in with_cta


class TestIntegration:
    """Integration tests"""
    
    @pytest.mark.asyncio
    async def test_cart_to_purchase_flow(self):
        """Test complete flow from cart to purchase"""
        # This would test the full flow with real MongoDB connection
        # Skipped in unit tests but important for integration testing
        pass
        
    @pytest.mark.asyncio
    async def test_order_to_review_flow(self):
        """Test complete flow from order to review"""
        # This would test the full flow with real MongoDB connection
        # Skipped in unit tests but important for integration testing
        pass


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])