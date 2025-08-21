# Core_db Collections Setup Guide

This guide explains how to set up and use the Core_db collections that clone data from Client_db.

## Overview

The Core_db contains two collections:
- `customer` - Clone of `users` collection from Client_db (renamed)
- `customer_profiles` - Clone of `customer_profiles` collection from Client_db (same name)

## Files Created

### Setup Scripts
- `scripts/setup_core_db_collections.py` - Creates Core_db collections with sample data
- `scripts/migrate_client_to_core_db.py` - Migrates data from Client_db to Core_db
- `scripts/test_core_db_collections.py` - Tests Core_db functionality

### Batch Files for Windows venv
- `run_core_db_setup.bat` - Run setup using Windows venv
- `run_core_db_migration.bat` - Run migration using Windows venv  
- `run_core_db_test.bat` - Run tests using Windows venv

### PowerShell Scripts
- `run_core_db_setup.ps1` - PowerShell version of setup script

## Usage Instructions

### Method 1: Using Windows Command Prompt
1. Open Command Prompt in the project directory
2. Run: `run_core_db_setup.bat`
3. Follow the prompts

### Method 2: Using PowerShell
1. Open PowerShell in the project directory
2. Run: `.\run_core_db_setup.ps1`
3. Follow the prompts

### Method 3: Manual Python execution (if venv issues)
1. Ensure you have motor and beanie installed: `pip install motor beanie`
2. Run: `python scripts/setup_core_db_collections.py`

## Step-by-Step Process

### Step 1: Create Collections
Run the setup script to create the Core_db collections with sample data:
```bash
python scripts/setup_core_db_collections.py
```

### Step 2: Migrate Data (Optional)
If you want to copy existing data from Client_db:
```bash
python scripts/migrate_client_to_core_db.py
```

### Step 3: Test Collections
Verify everything works correctly:
```bash
python scripts/test_core_db_collections.py
```

### Step 4: Verify Migration (Optional)
If you ran migration, verify it worked:
```bash
python scripts/migrate_client_to_core_db.py --verify
```

## Collection Schemas

### Customer Collection (customer)
```python
- phone_number: str (unique)
- email: str
- name: str  
- personal_info: Dict (age_group, gender, occupation, location)
- is_active: bool
- whatsapp_opt_in: bool
- last_active: datetime
- created_at: datetime
```

### Customer Profiles Collection (customer_profiles)
```python
- phone_number: str (reference to customer)
- user_name: str
- segments: List[str]
- loyalty_score: float
- average_order_value: float
- total_orders: int
- total_spent: float
- style_preferences: Dict
- buying_patterns: Dict
- ai_insights: Dict
- created_at: datetime
- updated_at: datetime
```

## Database Configuration

The scripts use these MongoDB settings:
- **Connection**: `MONGODB_URI` from environment or default connection string
- **Source Database**: `Client_db`
- **Target Database**: `Core_db`

## Collection Mapping

| Client_db | Core_db |
|-----------|---------|
| users | customer |
| customer_profiles | customer_profiles |

## Troubleshooting

### Issue: Missing Dependencies
**Solution**: Install required packages:
```bash
pip install motor beanie pymongo dnspython
```

### Issue: Connection Errors
**Solution**: Check MongoDB connection string and ensure database access

### Issue: Permission Errors
**Solution**: Ensure proper MongoDB permissions for both Client_db and Core_db

### Issue: Windows venv not working in WSL
**Solution**: Use the batch files directly in Windows Command Prompt or PowerShell

## Sample Queries

After setup, you can query Core_db like this:

```python
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

# Connect to Core_db
client = AsyncIOMotorClient("your_mongodb_uri")
await init_beanie(
    database=client["Core_db"],
    document_models=[Customer, CustomerProfile]
)

# Find customers
customers = await Customer.find_all().to_list()

# Find high-value customers  
high_value = await CustomerProfile.find(
    CustomerProfile.average_order_value > 5000
).to_list()

# Find by segments
vip_customers = await CustomerProfile.find(
    {"segments": {"$in": ["vip"]}}
).to_list()
```

## Next Steps

1. Update your application code to use Core_db instead of Client_db
2. Update any configuration files to point to Core_db
3. Test your application with the new database structure
4. Consider setting up regular data synchronization if needed

## Support

If you encounter issues:
1. Check the logs in the console output
2. Verify MongoDB connection and permissions
3. Ensure all required Python packages are installed
4. Test with a simple connection first before running full migration