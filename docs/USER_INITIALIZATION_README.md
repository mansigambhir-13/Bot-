# User Initialization System

This system automatically creates user database entries and populates session data when users message the WhatsApp bot.

## How It Works

### New User Flow
1. User sends first message: `"Hi, I want to see some shirts"`
2. System checks Redis for existing session → None found
3. System checks MongoDB for user → User doesn't exist
4. **Creates new User in database** with empty profile fields
5. **Creates CustomerProfile** with default segments: ["new"]
6. **Creates session** populated with user data (empty values, no hardcoded data)
7. **Marks session as initialized** to avoid future DB calls
8. Conversation continues with proper session data

### Existing User Flow
1. Returning user sends message: `"Show me blue shirts"`
2. System checks Redis → No active session (expired)
3. System checks MongoDB → User exists with profile data
4. **Loads user data into session**:
   - Name: "Priya Sharma" (from DB)
   - Location: "Bangalore" (from DB)
   - Addresses: Home address from DB
   - Preferences: From CustomerProfile
   - Purchase history: 5 orders, ₹25,000 spent
5. **Session created** with real user data
6. Conversation continues with personalized context

### Active Session Flow
1. User with active session sends message
2. System checks Redis → Session exists with `user_initialized=true`
3. **Uses existing session** - no DB calls needed
4. Fast response time

## Key Features

### ✅ No Hardcoded Values
- **Before**: All new sessions had name="Yathrath", address="Delhi"
- **After**: Empty strings if no data, or real user data from database

### ✅ Automatic Database Creation
- New users get full User + CustomerProfile entries automatically
- No manual user creation needed

### ✅ Smart Session Management
- Redis-first approach for performance
- Only hits DB when session doesn't exist or isn't initialized
- Marks sessions as initialized to prevent repeated DB calls

### ✅ Real Data Population
- Names, addresses, purchase history from database
- Customer segments and personas from profiles
- Personalization data available immediately

## Files Changed

### New Files
- `src/services/user_initialization_service.py` - Main initialization logic

### Updated Files
- `src/core/session_manager.py` - Removed hardcoded "Yathrath", "Delhi"
- `src/webhook/twilio_webhook.py` - Uses initialization service
- `src/webhook/enablex_webhook.py` - Uses initialization service
- `src/core/prompts/clothing_bot_prompt.md` - Updated minimal input rule

## Usage

The system works automatically - no code changes needed in message handlers. When any webhook receives a message:

```python
# OLD CODE (removed):
user = await User.find_one({"phone_number": from_number})
if not user:
    user = User(phone_number=from_number)
    await user.save()
session = await session_manager.get_session_with_personalization(from_number)

# NEW CODE (automatic):
from src.services.user_initialization_service import UserInitializationService
user_init_service = UserInitializationService(session_manager)
session = await user_init_service.initialize_user_session(from_number)
```

## Benefits

1. **Better User Experience**: Real names and addresses in conversations
2. **No Manual Setup**: Users auto-created on first message
3. **Performance**: Redis caching prevents repeated DB calls
4. **Personalization**: Customer data available from first interaction
5. **Data Integrity**: Proper database relationships maintained

## Testing

Run the test script to verify functionality:

```bash
python test_user_initialization.py
```

The test creates sample users and verifies:
- New users get database entries
- Existing users load their data
- Sessions cache properly in Redis
- No hardcoded values appear
- Performance is maintained