# MongoDB Atlas Setup Script

This script sets up MongoDB Atlas collections for the AI Personal Shopper system based on the schema documentation.

## Features

- Reads schema from `docs/DATABASE_SCHEMA_DOCUMENTATION.md`
- Connects to MongoDB Atlas using connection string from `.env` file
- Creates `ai_personal_shopper` database
- Creates `users` and `customer_profiles` collections
- Generates 5 realistic Indian users with diverse profiles
- Creates all required indexes for optimal performance
- Inserts sample data with proper relationships

## Prerequisites

1. Python 3.8+
2. MongoDB Atlas connection string in `.env` file
3. Required Python packages

## Installation

```bash
# Install required packages
pip install -r setup_requirements.txt
```

## Usage

```bash
# Run the setup script
python setup_mongodb_collections.py
```

## Sample Data Generated

The script generates 5 diverse Indian users with:

### User Profiles
- Realistic Indian names and phone numbers
- Various cities: Mumbai, Bangalore, Delhi, Chennai, etc.
- Different age groups: 18-24, 25-35, 36-45, etc.
- Diverse occupations: Software Engineer, Doctor, Business Owner, etc.
- Complete addresses (home and office)

### Customer Segments
- **Value-based**: VIP, high_value, regular, new
- **Style-based**: ethnic_lover, western_wear, formal_dresser
- **Behavior-based**: frequent_buyer, occasional_buyer
- **Time-based**: weekend_shopper, evening_shopper

### AI Personas
- **Premium_Buyer**: High spenders (>₹100k)
- **Smart_Shopper**: Value-conscious buyers (₹50k-100k)
- **Practical_Buyer**: Functional shoppers (₹20k-50k)
- **Bargain_Hunter**: Budget-conscious (<₹20k)

### Data Relationships
- Each user has a corresponding customer profile
- Phone number links both collections
- Realistic purchase history and spending patterns
- AI-generated insights based on spending behavior

## Collections Created

### 1. `users` Collection
- Basic user information
- Personal details and addresses
- Purchase history
- WhatsApp opt-in status

### 2. `customer_profiles` Collection
- Style preferences
- Buying patterns
- AI insights and predictions
- Communication preferences
- Behavioral analytics

## Indexes Created

### Users Collection
- `phone_number` (unique)
- `email`
- `last_active` (descending)
- `created_at`

### Customer Profiles Collection
- `phone_number` (unique)
- `segments`
- `ai_insights.churn_risk` (descending)
- `ai_insights.predicted_lifetime_value` (descending)
- `last_interaction` (descending)

## Sample Output

```
✅ Successfully connected to MongoDB Atlas!
📁 Using database: ai_personal_shopper
📦 Created collections: users, customer_profiles
🔨 Creating indexes...
✅ Created indexes for both collections

👤 User 1:
   Name: Priya Sharma
   Phone: +919876543210
   Location: Bangalore
   Persona: Smart_Shopper
   Segments: regular, frequent_buyer, ethnic_lover, weekend_shopper

[... more users ...]

✅ MongoDB setup completed successfully!
```

## Verification

The script automatically verifies:
- Connection to MongoDB Atlas
- Successful creation of collections
- Insertion of all sample data
- Creation of all indexes
- Sample queries to find VIP and high-value customers

## Notes

- The script drops existing collections before creating new ones
- All data is generated randomly but follows realistic patterns
- Dates are properly formatted with timezone information
- Relationships between collections are maintained via phone_number