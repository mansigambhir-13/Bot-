# Migration Notes - Removed MongoDB Models

## Summary
All MongoDB model definitions have been removed since data is now stored in external systems:
- **Products**: Stored in Supabase (not MongoDB)
- **Orders**: Handled via API (not stored in DB)
- **Users**: Stored in Core_db `customer` collection
- **Customer Profiles**: Stored in Core_db `customer_profiles` collection
- **Try-on Sessions**: Stored in Redis
- **Memory Profiles**: Handled by Mem0

## Models Removed
1. `Clothes` - Products are in Supabase
2. `User` - Data is in Core_db
3. `TryOnSession` - Sessions are in Redis
4. `Order` - Orders via API
5. `UserMemoryProfile` - Mem0 handles this
6. `CustomerProfile` - Already in Core_db

## Files Updated
1. `src/models/database.py` - All models commented out, init_db uses empty list
2. `src/models/__init__.py` - Only exports `init_db`
3. `src/webhook/enablex_webhook.py` - Removed User import
4. `src/services/mongodb_data_loader.py` - Uses direct MongoDB access

## Files That May Need Updates (if actively used)
These files import the deprecated models but may not be critical:
- Test files in `/tests/` directory
- Scripts in `/scripts/` directory
- Miscellaneous files in `/miscellaneous/` directory

## Direct MongoDB Access
Instead of using Beanie models, use direct MongoDB access:

```python
# Access Core_db directly
client = AsyncIOMotorClient(mongo_uri)
core_db = client['Core_db']
customer_collection = core_db['customer']
profile_collection = core_db['customer_profiles']

# Query example
user = await customer_collection.find_one({"phone_number": phone_number})
```

## No Collections Created
With these changes, NO new collections will be created in any database when the application starts.