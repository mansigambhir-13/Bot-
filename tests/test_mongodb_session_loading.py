"""
Test MongoDB data loading into sessions
"""
import asyncio
import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock, patch

from src.core.session_manager import SessionManager
from src.models.database import User
from src.models.customer_profile import CustomerProfile


@pytest.mark.asyncio
async def test_create_session_with_db_data():
    """Test that new sessions load data from MongoDB"""
    
    # Mock Redis client
    mock_redis = AsyncMock()
    mock_redis.get.return_value = None  # No existing session
    
    # Create session manager
    session_manager = SessionManager(mock_redis)
    
    # Mock user data
    mock_user = Mock(spec=User)
    mock_user.name = "Priya Sharma"
    mock_user.email = "priya@example.com"
    mock_user.phone_number = "+919876543210"
    mock_user.personal_info = {
        "location": "Bangalore",
        "age_group": "25-35",
        "gender": "female",
        "occupation": "Software Engineer"
    }
    mock_user.total_orders = 5
    mock_user.total_spent = 15000
    mock_user.first_purchase_date = datetime.now(timezone.utc)
    mock_user.last_active = datetime.now(timezone.utc)
    mock_user.addresses = [
        {
            "type": "home",
            "line1": "123 MG Road",
            "city": "Bangalore",
            "pincode": "560001"
        }
    ]
    mock_user.whatsapp_opt_in = True
    
    # Mock customer profile
    mock_profile = Mock(spec=CustomerProfile)
    mock_profile.phone_number = "+919876543210"
    mock_profile.segments = ["repeat_buyer", "premium"]
    mock_profile.loyalty_score = 8.5
    mock_profile.style_preferences = {
        "preferred_colors": ["blue", "green"],
        "favorite_brands": ["Zara", "H&M"],
        "preferred_sizes": {"tops": "M", "dresses": "L"},
        "style_types": ["casual", "ethnic"]
    }
    mock_profile.buying_patterns = {
        "average_order_value": 3000,
        "preferred_price_range": {"min": 1000, "max": 5000},
        "purchase_frequency": "monthly",
        "preferred_categories": ["kurtis", "dresses"]
    }
    mock_profile.ai_insights = {
        "price_sensitivity": "medium",
        "decision_making_style": "researcher"
    }
    mock_profile.communication = {
        "preferred_language": "en",
        "message_frequency_preference": "weekly"
    }
    
    # Mock the MongoDB loader
    with patch('src.core.session_manager.get_mongodb_loader') as mock_get_loader:
        mock_loader = AsyncMock()
        mock_loader.load_all_user_data.return_value = (mock_user, mock_profile)
        mock_loader.format_for_session.return_value = {
            "user_info": {
                "name": "Priya Sharma",
                "email": "priya@example.com",
                "location": "Bangalore"
            },
            "user_physical_profile": {
                "age_group": "25-35",
                "gender": "female",
                "occupation": "Software Engineer"
            },
            "user_purchase_pattern": {
                "total_purchases": 5,
                "lifetime_value": 15000
            },
            "user_segments": ["repeat_buyer", "premium"],
            "loyalty_metrics": {
                "score": 8.5,
                "tier": "gold"
            },
            "style_preferences": {
                "preferred_colors": ["blue", "green"],
                "favorite_brands": ["Zara", "H&M"]
            },
            "addresses": mock_user.addresses
        }
        mock_get_loader.return_value = mock_loader
        
        # Create session with DB data
        session = await session_manager._create_session_with_db_data("+919876543210")
        
        # Verify MongoDB loader was called
        mock_loader.load_all_user_data.assert_called_once_with("+919876543210")
        
        # Verify session has DB data
        assert session["user_data"]["user_info"]["name"] == "Priya Sharma"
        assert session["user_data"]["user_info"]["email"] == "priya@example.com"
        assert session["user_data"]["user_info"]["location"] == "Bangalore"
        
        # Verify legacy fields are also updated
        assert session["user_details"]["name"] == "Priya Sharma"
        assert session["user_details"]["address"] == "Bangalore"
        
        # Verify segments and loyalty
        assert session["user_data"]["user_segments"] == ["repeat_buyer", "premium"]
        assert session["user_data"]["loyalty_metrics"]["score"] == 8.5
        
        # Verify addresses
        assert len(session["user_data"]["addresses"]) == 1
        assert session["user_data"]["addresses"][0]["city"] == "Bangalore"
        
        # Verify DB load markers
        assert session["db_data_loaded"] == True
        assert "db_load_timestamp" in session


@pytest.mark.asyncio
async def test_create_session_no_db_data():
    """Test session creation when no DB data exists"""
    
    # Mock Redis client
    mock_redis = AsyncMock()
    mock_redis.get.return_value = None
    
    session_manager = SessionManager(mock_redis)
    
    # Mock MongoDB loader returning no data
    with patch('src.core.session_manager.get_mongodb_loader') as mock_get_loader:
        mock_loader = AsyncMock()
        mock_loader.load_all_user_data.return_value = (None, None)
        mock_get_loader.return_value = mock_loader
        
        # Create session
        session = await session_manager._create_session_with_db_data("+919876543210")
        
        # Verify it's a new session with defaults
        assert session["user_data"]["user_info"]["name"] == ""
        assert session["user_data"]["user_info"]["email"] == ""
        assert session["phone_number"] == "+919876543210"
        
        # Verify no DB data loaded marker
        assert session.get("db_data_loaded") is None


@pytest.mark.asyncio
async def test_get_session_calls_db_loader():
    """Test that get_session calls DB loader for new sessions"""
    
    # Mock Redis client
    mock_redis = AsyncMock()
    mock_redis.get.return_value = None  # No existing session
    
    session_manager = SessionManager(mock_redis)
    
    # Mock the _create_session_with_db_data method
    mock_create = AsyncMock(return_value={"test": "session"})
    session_manager._create_session_with_db_data = mock_create
    
    # Get session
    session = await session_manager.get_session("+919876543210")
    
    # Verify DB loader was called
    mock_create.assert_called_once_with("+919876543210")
    
    # Verify session was saved
    mock_redis.setex.assert_called_once()


if __name__ == "__main__":
    asyncio.run(test_create_session_with_db_data())
    asyncio.run(test_create_session_no_db_data())
    asyncio.run(test_get_session_calls_db_loader())
    print("All tests passed!")