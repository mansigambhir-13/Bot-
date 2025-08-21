"""
Setup Core_db Collections - Clone from Client_db
Creates customer_profiles and customer collections in Core_db MongoDB database
"""
import asyncio
import os
import sys
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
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
CORE_DB_NAME = "Core_db"


class Customer(Document):
    """Customer collection schema (renamed from User)"""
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
        name = "customer"  # Collection name changed from "users" to "customer"
        indexes = [
            "phone_number",
            "email",
            [("last_active", DESCENDING)],
            "created_at"
        ]


class CustomerProfile(Document):
    """Customer Profile collection schema (same name as Client_db)"""
    phone_number: str = Field(..., description="Reference to customer phone number")
    user_name: str = Field(..., description="Customer's name for reference")
    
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
        name = "customer_profiles"  # Same collection name as Client_db
        indexes = [
            "phone_number",
            "segments",
            [("loyalty_score", DESCENDING)],
            [("average_order_value", DESCENDING)]
        ]


def generate_sample_core_customers() -> List[Dict[str, Any]]:
    """Generate sample customers for Core_db (different from Client_db data)"""
    
    customers_data = [
        {
            "customer": {
                "phone_number": "+919988776655",
                "email": "kavita.singh@gmail.com",
                "name": "Kavita Singh",
                "personal_info": {
                    "age_group": "28-35",
                    "gender": "female",
                    "occupation": "Marketing Manager",
                    "location": "Pune"
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "last_active": datetime.now(timezone.utc) - timedelta(hours=1)
            },
            "profile": {
                "segments": ["power_shopper", "brand_conscious", "early_adopter"],
                "loyalty_score": 9.1,
                "average_order_value": 4500.0,
                "total_orders": 28,
                "total_spent": 126000.0,
                "style_preferences": {
                    "preferred_colors": ["emerald", "navy", "burgundy"],
                    "favorite_brands": ["Tommy Hilfiger", "Calvin Klein", "Levis"],
                    "preferred_sizes": {"tops": "M", "bottoms": "32"},
                    "style_types": ["contemporary", "smart_casual", "minimalist"]
                },
                "buying_patterns": {
                    "purchase_frequency": "bi_weekly",
                    "preferred_price_range": {"min": 2000, "max": 7000},
                    "seasonal_patterns": ["spring_summer", "pre_winter"],
                    "preferred_categories": ["blazers", "dresses", "premium_denim"]
                },
                "ai_insights": {
                    "shopping_persona": "Sophisticated Trendsetter",
                    "price_sensitivity": "low",
                    "brand_loyalty": "high",
                    "decision_making_style": "trend_conscious"
                }
            }
        },
        {
            "customer": {
                "phone_number": "+918877665544",
                "email": "rohit.agarwal@yahoo.com",
                "name": "Rohit Agarwal",
                "personal_info": {
                    "age_group": "30-38",
                    "gender": "male",
                    "occupation": "IT Consultant",
                    "location": "Gurgaon"
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "last_active": datetime.now(timezone.utc) - timedelta(hours=4)
            },
            "profile": {
                "segments": ["tech_professional", "quality_seeker", "occasional_premium"],
                "loyalty_score": 7.8,
                "average_order_value": 3200.0,
                "total_orders": 22,
                "total_spent": 70400.0,
                "style_preferences": {
                    "preferred_colors": ["charcoal", "royal_blue", "olive"],
                    "favorite_brands": ["Van Heusen", "Allen Solly", "United Colors of Benetton"],
                    "preferred_sizes": {"shirts": "42", "trousers": "34"},
                    "style_types": ["business_casual", "smart", "contemporary"]
                },
                "buying_patterns": {
                    "purchase_frequency": "monthly",
                    "preferred_price_range": {"min": 1800, "max": 5000},
                    "seasonal_patterns": ["corporate_collection", "festive_wear"],
                    "preferred_categories": ["formal_shirts", "chinos", "polo_tshirts"]
                },
                "ai_insights": {
                    "shopping_persona": "Professional Pragmatist",
                    "price_sensitivity": "medium",
                    "brand_loyalty": "medium_high",
                    "decision_making_style": "value_oriented"
                }
            }
        },
        {
            "customer": {
                "phone_number": "+917766554433",
                "email": "meera.joshi@gmail.com",
                "name": "Meera Joshi",
                "personal_info": {
                    "age_group": "24-30",
                    "gender": "female",
                    "occupation": "Graphic Designer",
                    "location": "Mumbai"
                },
                "is_active": True,
                "whatsapp_opt_in": True,
                "last_active": datetime.now(timezone.utc) - timedelta(hours=8)
            },
            "profile": {
                "segments": ["creative_professional", "experimental", "sustainable_shopper"],
                "loyalty_score": 6.5,
                "average_order_value": 2800.0,
                "total_orders": 19,
                "total_spent": 53200.0,
                "style_preferences": {
                    "preferred_colors": ["mustard", "terracotta", "sage_green"],
                    "favorite_brands": ["FabIndia", "Global Desi", "Anokhi"],
                    "preferred_sizes": {"kurtis": "M", "dresses": "S"},
                    "style_types": ["bohemian", "ethnic_contemporary", "artsy"]
                },
                "buying_patterns": {
                    "purchase_frequency": "monthly",
                    "preferred_price_range": {"min": 1200, "max": 4500},
                    "seasonal_patterns": ["handloom_collections", "artisan_specials"],
                    "preferred_categories": ["ethnic_fusion", "handcrafted", "sustainable_fashion"]
                },
                "ai_insights": {
                    "shopping_persona": "Conscious Creative",
                    "price_sensitivity": "medium",
                    "brand_loyalty": "medium",
                    "decision_making_style": "values_driven"
                }
            }
        }
    ]
    
    return customers_data


async def setup_core_db_collections():
    """Setup Core_db collections with proper schemas and sample data"""
    
    try:
        # Connect to MongoDB
        client = AsyncIOMotorClient(MONGODB_URI)
        
        # Initialize Beanie with Core_db database
        await init_beanie(
            database=client[CORE_DB_NAME],
            document_models=[Customer, CustomerProfile]
        )
        
        logger.info(f"Connected to MongoDB database: {CORE_DB_NAME}")
        
        # Check if collections already exist and have data
        customer_count = await Customer.count()
        profile_count = await CustomerProfile.count()
        
        if customer_count > 0 or profile_count > 0:
            logger.info(f"Found existing data: {customer_count} customers, {profile_count} profiles")
            user_input = input("Collections already have data. Clear and recreate? (y/N): ")
            if user_input.lower() != 'y':
                logger.info("Keeping existing data. Setup cancelled.")
                client.close()
                return
        
        # Clear existing data if requested
        if customer_count > 0 or profile_count > 0:
            await Customer.delete_all()
            await CustomerProfile.delete_all()
            logger.info("Cleared existing data")
        
        # Generate sample data
        sample_data = generate_sample_core_customers()
        
        # Insert customers and profiles
        for data in sample_data:
            # Create customer (renamed from user)
            customer = Customer(**data["customer"])
            await customer.insert()
            logger.info(f"Created customer: {customer.name} ({customer.phone_number})")
            
            # Create customer profile
            profile_data = data["profile"]
            profile_data["phone_number"] = customer.phone_number
            profile_data["user_name"] = customer.name
            
            profile = CustomerProfile(**profile_data)
            await profile.insert()
            logger.info(f"Created profile for: {customer.name}")
        
        # Verify data
        customer_count = await Customer.count()
        profile_count = await CustomerProfile.count()
        
        logger.info(f"\nCore_db setup completed successfully!")
        logger.info(f"Total customers created: {customer_count}")
        logger.info(f"Total profiles created: {profile_count}")
        
        # Display sample queries to verify functionality
        logger.info("\nSample Queries:")
        
        # High value customers
        high_value = await CustomerProfile.find(
            CustomerProfile.average_order_value > 3000
        ).to_list()
        logger.info(f"High value customers (AOV > 3000): {len(high_value)}")
        
        # Power shoppers
        power_shoppers = await CustomerProfile.find(
            {"segments": {"$in": ["power_shopper"]}}
        ).to_list()
        logger.info(f"Power shoppers: {len(power_shoppers)}")
        
        # Recent active customers
        recent_active = await Customer.find(
            Customer.last_active > datetime.now(timezone.utc) - timedelta(hours=12)
        ).to_list()
        logger.info(f"Active in last 12 hours: {len(recent_active)}")
        
        # Display a sample customer with profile
        sample_customer = await Customer.find_one(Customer.phone_number == "+919988776655")
        sample_profile = await CustomerProfile.find_one(
            CustomerProfile.phone_number == "+919988776655"
        )
        
        if sample_customer and sample_profile:
            logger.info("\nSample Customer Details:")
            logger.info(f"Name: {sample_customer.name}")
            logger.info(f"Phone: {sample_customer.phone_number}")
            logger.info(f"Location: {sample_customer.personal_info.get('location')}")
            logger.info(f"Segments: {', '.join(sample_profile.segments)}")
            logger.info(f"Loyalty Score: {sample_profile.loyalty_score}")
            logger.info(f"Average Order Value: ₹{sample_profile.average_order_value}")
        
        logger.info(f"\nCollections created in {CORE_DB_NAME}:")
        logger.info("- customer (equivalent to users in Client_db)")
        logger.info("- customer_profiles (same name as Client_db)")
        
        # Close connection
        client.close()
        
    except Exception as e:
        logger.error(f"Error setting up Core_db collections: {e}")
        raise


async def main():
    """Main function"""
    logger.info("Starting Core_db Collections Setup")
    logger.info(f"Target Database: {CORE_DB_NAME}")
    logger.info(f"Collections to create: customer, customer_profiles")
    logger.info("-" * 60)
    
    await setup_core_db_collections()


if __name__ == "__main__":
    asyncio.run(main())