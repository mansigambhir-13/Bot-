"""
Setup MongoDB Collections for Users and Customer Profiles
Creates collections with sample data in MongoDB Atlas
"""
import asyncio
import os
import sys
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
import random
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie, Document
from pydantic import Field
from pymongo import ASCENDING, DESCENDING
import logging

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MongoDB connection string
MONGODB_URI = "mongodb+srv://naveen:1mFGyIaQNk59ATlj@customer-connect.cmdnf3p.mongodb.net/?retryWrites=true&w=majority&appName=customer-connect"
DB_NAME = "Client_db"


class User(Document):
    """User collection schema"""
    phone_number: str = Field(..., description="Unique phone number")
    email: str = Field(..., description="Email address")
    name: str = Field(..., description="User's full name")
    
    # Additional fields for completeness
    personal_info: Dict[str, Any] = Field(default_factory=lambda: {
        "age_group": None,
        "gender": None,
        "occupation": None,
        "location": None
    })
    
    is_active: bool = Field(default=True)
    whatsapp_opt_in: bool = Field(default=True)
    last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "users"
        indexes = [
            "phone_number",
            "email",
            [("last_active", DESCENDING)],
            "created_at"
        ]


class CustomerProfile(Document):
    """Customer Profile collection schema"""
    phone_number: str = Field(..., description="Reference to user phone number")
    user_name: str = Field(..., description="User's name for reference")
    
    # Customer segments
    segments: List[str] = Field(default_factory=list)
    
    # Buying metrics
    loyalty_score: float = Field(default=0.0)
    average_order_value: float = Field(default=0.0)
    total_orders: int = Field(default=0)
    total_spent: float = Field(default=0.0)
    
    # Style preferences
    style_preferences: Dict[str, Any] = Field(default_factory=lambda: {
        "preferred_colors": [],
        "favorite_brands": [],
        "preferred_sizes": {},
        "style_types": []
    })
    
    # Buying patterns
    buying_patterns: Dict[str, Any] = Field(default_factory=lambda: {
        "purchase_frequency": None,
        "preferred_price_range": {"min": 0, "max": 0},
        "seasonal_patterns": [],
        "preferred_categories": []
    })
    
    # AI insights
    ai_insights: Dict[str, Any] = Field(default_factory=lambda: {
        "shopping_persona": None,
        "price_sensitivity": None,
        "brand_loyalty": None,
        "decision_making_style": None
    })
    
    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Settings:
        name = "customer_profiles"
        indexes = [
            "phone_number",
            "segments",
            [("loyalty_score", DESCENDING)],
            [("average_order_value", DESCENDING)]
        ]


def generate_sample_users() -> List[Dict[str, Any]]:
    """Generate 5 realistic Indian users with diverse profiles"""
    
    users_data = [
        {
            "user": {
                "phone_number": "+919876543210",
                "email": "priya.sharma@gmail.com",
                "name": "Priya Sharma",
                "personal_info": {
                    "age_group": "25-34",
                    "gender": "female",
                    "occupation": "Software Engineer",
                    "location": "Bangalore"
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "last_active": datetime.now(timezone.utc) - timedelta(hours=2)
            },
            "profile": {
                "segments": ["tech_savvy", "frequent_buyer", "premium"],
                "loyalty_score": 8.5,
                "average_order_value": 3500.0,
                "total_orders": 24,
                "total_spent": 84000.0,
                "style_preferences": {
                    "preferred_colors": ["blue", "black", "white"],
                    "favorite_brands": ["Zara", "H&M", "Marks & Spencer"],
                    "preferred_sizes": {"tops": "M", "bottoms": "30"},
                    "style_types": ["casual", "business_casual", "western"]
                },
                "buying_patterns": {
                    "purchase_frequency": "monthly",
                    "preferred_price_range": {"min": 1500, "max": 5000},
                    "seasonal_patterns": ["summer_collection", "festive_wear"],
                    "preferred_categories": ["dresses", "tops", "denims"]
                },
                "ai_insights": {
                    "shopping_persona": "Fashion Forward Professional",
                    "price_sensitivity": "medium",
                    "brand_loyalty": "high",
                    "decision_making_style": "research_oriented"
                }
            }
        },
        {
            "user": {
                "phone_number": "+919123456789",
                "email": "amit.patel@yahoo.com",
                "name": "Amit Patel",
                "personal_info": {
                    "age_group": "35-44",
                    "gender": "male",
                    "occupation": "Business Owner",
                    "location": "Mumbai"
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "last_active": datetime.now(timezone.utc) - timedelta(days=1)
            },
            "profile": {
                "segments": ["vip", "high_spender", "formal_wear_enthusiast"],
                "loyalty_score": 9.2,
                "average_order_value": 8500.0,
                "total_orders": 18,
                "total_spent": 153000.0,
                "style_preferences": {
                    "preferred_colors": ["navy", "grey", "white", "black"],
                    "favorite_brands": ["Raymond", "Louis Philippe", "Arrow"],
                    "preferred_sizes": {"shirts": "40", "trousers": "34"},
                    "style_types": ["formal", "business", "ethnic"]
                },
                "buying_patterns": {
                    "purchase_frequency": "bi_monthly",
                    "preferred_price_range": {"min": 5000, "max": 15000},
                    "seasonal_patterns": ["wedding_season", "corporate_collection"],
                    "preferred_categories": ["suits", "formal_shirts", "ethnic_wear"]
                },
                "ai_insights": {
                    "shopping_persona": "Premium Business Buyer",
                    "price_sensitivity": "low",
                    "brand_loyalty": "very_high",
                    "decision_making_style": "quick_decisive"
                }
            }
        },
        {
            "user": {
                "phone_number": "+918765432109",
                "email": "sneha.reddy@gmail.com",
                "name": "Sneha Reddy",
                "personal_info": {
                    "age_group": "18-24",
                    "gender": "female",
                    "occupation": "College Student",
                    "location": "Hyderabad"
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "last_active": datetime.now(timezone.utc) - timedelta(hours=6)
            },
            "profile": {
                "segments": ["gen_z", "budget_conscious", "trend_follower"],
                "loyalty_score": 6.8,
                "average_order_value": 1200.0,
                "total_orders": 15,
                "total_spent": 18000.0,
                "style_preferences": {
                    "preferred_colors": ["pink", "yellow", "pastel_shades"],
                    "favorite_brands": ["Forever21", "Westside", "Max"],
                    "preferred_sizes": {"tops": "S", "bottoms": "28"},
                    "style_types": ["trendy", "casual", "indo_western"]
                },
                "buying_patterns": {
                    "purchase_frequency": "occasional",
                    "preferred_price_range": {"min": 500, "max": 2000},
                    "seasonal_patterns": ["college_fest", "summer_vacation"],
                    "preferred_categories": ["crop_tops", "jeans", "kurtis"]
                },
                "ai_insights": {
                    "shopping_persona": "Trendy Student Shopper",
                    "price_sensitivity": "high",
                    "brand_loyalty": "low",
                    "decision_making_style": "influenced_by_peers"
                }
            }
        },
        {
            "user": {
                "phone_number": "+917890123456",
                "email": "rajesh.kumar@hotmail.com",
                "name": "Rajesh Kumar",
                "personal_info": {
                    "age_group": "45-54",
                    "gender": "male",
                    "occupation": "Government Employee",
                    "location": "Delhi"
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "last_active": datetime.now(timezone.utc) - timedelta(days=3)
            },
            "profile": {
                "segments": ["traditional", "value_seeker", "family_shopper"],
                "loyalty_score": 7.5,
                "average_order_value": 2800.0,
                "total_orders": 12,
                "total_spent": 33600.0,
                "style_preferences": {
                    "preferred_colors": ["white", "cream", "brown"],
                    "favorite_brands": ["Manyavar", "FabIndia", "Peter England"],
                    "preferred_sizes": {"shirts": "42", "trousers": "36"},
                    "style_types": ["traditional", "ethnic", "comfort_wear"]
                },
                "buying_patterns": {
                    "purchase_frequency": "quarterly",
                    "preferred_price_range": {"min": 1500, "max": 4000},
                    "seasonal_patterns": ["festival_season", "family_occasions"],
                    "preferred_categories": ["kurtas", "formal_trousers", "ethnic_sets"]
                },
                "ai_insights": {
                    "shopping_persona": "Traditional Family Man",
                    "price_sensitivity": "medium",
                    "brand_loyalty": "medium",
                    "decision_making_style": "comfort_focused"
                }
            }
        },
        {
            "user": {
                "phone_number": "+916543210987",
                "email": "anita.nair@gmail.com",
                "name": "Anita Nair",
                "personal_info": {
                    "age_group": "35-44",
                    "gender": "female",
                    "occupation": "Doctor",
                    "location": "Chennai"
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "last_active": datetime.now(timezone.utc) - timedelta(hours=12)
            },
            "profile": {
                "segments": ["professional", "quality_conscious", "occasional_luxury"],
                "loyalty_score": 8.0,
                "average_order_value": 4200.0,
                "total_orders": 20,
                "total_spent": 84000.0,
                "style_preferences": {
                    "preferred_colors": ["maroon", "green", "gold"],
                    "favorite_brands": ["W", "Biba", "Global Desi"],
                    "preferred_sizes": {"kurtis": "L", "sarees": "standard"},
                    "style_types": ["ethnic", "fusion", "formal_ethnic"]
                },
                "buying_patterns": {
                    "purchase_frequency": "bi_monthly",
                    "preferred_price_range": {"min": 2500, "max": 6000},
                    "seasonal_patterns": ["festive_collection", "wedding_season"],
                    "preferred_categories": ["sarees", "salwar_suits", "ethnic_gowns"]
                },
                "ai_insights": {
                    "shopping_persona": "Sophisticated Professional",
                    "price_sensitivity": "low_to_medium",
                    "brand_loyalty": "high",
                    "decision_making_style": "quality_driven"
                }
            }
        }
    ]
    
    return users_data


async def setup_collections():
    """Setup MongoDB collections with sample data"""
    
    try:
        # Connect to MongoDB
        client = AsyncIOMotorClient(MONGODB_URI)
        
        # Initialize Beanie with the database
        await init_beanie(
            database=client[DB_NAME],
            document_models=[User, CustomerProfile]
        )
        
        logger.info(f"Connected to MongoDB database: {DB_NAME}")
        
        # Clear existing data (optional)
        await User.delete_all()
        await CustomerProfile.delete_all()
        logger.info("Cleared existing data")
        
        # Generate sample data
        sample_data = generate_sample_users()
        
        # Insert users and profiles
        for data in sample_data:
            # Create user
            user = User(**data["user"])
            await user.insert()
            logger.info(f"Created user: {user.name} ({user.phone_number})")
            
            # Create customer profile
            profile_data = data["profile"]
            profile_data["phone_number"] = user.phone_number
            profile_data["user_name"] = user.name
            
            profile = CustomerProfile(**profile_data)
            await profile.insert()
            logger.info(f"Created profile for: {user.name}")
        
        # Verify data
        user_count = await User.count()
        profile_count = await CustomerProfile.count()
        
        logger.info(f"\nSetup completed successfully!")
        logger.info(f"Total users created: {user_count}")
        logger.info(f"Total profiles created: {profile_count}")
        
        # Display sample queries
        logger.info("\nSample Queries:")
        
        # High value customers
        high_value = await CustomerProfile.find(
            CustomerProfile.average_order_value > 4000
        ).to_list()
        logger.info(f"High value customers (AOV > 4000): {len(high_value)}")
        
        # VIP segment
        vip_customers = await CustomerProfile.find(
            {"segments": {"$in": ["vip"]}}
        ).to_list()
        logger.info(f"VIP customers: {len(vip_customers)}")
        
        # Recent active users
        recent_active = await User.find(
            User.last_active > datetime.now(timezone.utc) - timedelta(days=1)
        ).to_list()
        logger.info(f"Active in last 24 hours: {len(recent_active)}")
        
        # Display a sample user with profile
        sample_user = await User.find_one(User.phone_number == "+919876543210")
        sample_profile = await CustomerProfile.find_one(
            CustomerProfile.phone_number == "+919876543210"
        )
        
        if sample_user and sample_profile:
            logger.info("\nSample User Details:")
            logger.info(f"Name: {sample_user.name}")
            logger.info(f"Phone: {sample_user.phone_number}")
            logger.info(f"Location: {sample_user.personal_info.get('location')}")
            logger.info(f"Segments: {', '.join(sample_profile.segments)}")
            logger.info(f"Loyalty Score: {sample_profile.loyalty_score}")
            logger.info(f"Average Order Value: ₹{sample_profile.average_order_value}")
        
        # Close connection
        client.close()
        
    except Exception as e:
        logger.error(f"Error setting up collections: {e}")
        raise


async def main():
    """Main function"""
    logger.info("Starting MongoDB Collections Setup")
    logger.info(f"Database: {DB_NAME}")
    logger.info(f"Collections: users, customer_profiles")
    logger.info("-" * 50)
    
    await setup_collections()


if __name__ == "__main__":
    asyncio.run(main())