# Complete Mem0 and MongoDB Integration Flow

## System Architecture Overview

```
┌─────────────────┐     ┌──────────────┐     ┌─────────────────┐
│   WhatsApp      │────▶│   Webhook    │────▶│ Session Manager │
│   User          │     │   Server     │     │    (Redis)      │
└─────────────────┘     └──────────────┘     └─────────────────┘
                                                       │
                                                       ▼
                                             ┌─────────────────┐
                                             │ Personalization │
                                             │    Service      │
                                             └─────────────────┘
                                                    │    │
                                    ┌───────────────┘    └────────────────┐
                                    ▼                                     ▼
                            ┌──────────────┐                    ┌──────────────────┐
                            │    Mem0      │                    │   LLM Parser     │
                            │   Manager    │◀───────────────────│ (GPT-4/Azure)    │
                            └──────────────┘                    └──────────────────┘
                                    │                                     │
                                    ▼                                     ▼
                            ┌──────────────┐                    ┌──────────────────┐
                            │    Qdrant    │                    │  MongoDB Sync    │
                            │ Vector Store │                    │    Service       │
                            └──────────────┘                    └──────────────────┘
                                                                         │
                                                    ┌────────────────────┴────────────────────┐
                                                    ▼                                         ▼
                                            ┌──────────────┐                        ┌──────────────────┐
                                            │    Users     │                        │ CustomerProfiles │
                                            │  Collection  │                        │   Collection     │
                                            └──────────────┘                        └──────────────────┘
```

## Mem0 Message Processing Flow Diagram

```
User Message: "I'm Priya, I like cotton sarees under 3000"
                            │
                            ▼
                    ┌───────────────────┐
                    │   Add to Mem0     │
                    └───────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│ Raw Storage     │ │ Embedding Gen   │ │ Custom Prompts  │
│ - Store text    │ │ - Create vector │ │ - Apply prompts │
│ - Add metadata  │ │ - 1536 dims     │ │ - Extract facts │
└─────────────────┘ └─────────────────┘ └─────────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            ▼
                    ┌───────────────────┐
                    │ Qdrant Storage    │
                    │ - Vector index    │
                    │ - Fact payload    │
                    │ - Metadata        │
                    └───────────────────┘
                            │
                ┌───────────┴───────────┐
                ▼                       ▼
        ┌─────────────────┐     ┌─────────────────┐
        │ Fact Extraction │     │ MongoDB Sync    │
        │ Results:        │     │ - Real-time     │
        │ name: Priya     │────▶│ - Batch         │
        │ budget: 3000    │     │ - LLM parsing   │
        │ fabric: cotton  │     └─────────────────┘
        └─────────────────┘

```

## 1. Initial User Interaction Flow

### Step 1: Message Reception
```python
# src/webhook/twilio_webhook.py or enablex_webhook.py
async def handle_message(request):
    phone_number = extract_phone_number(request)
    message = extract_message(request)
    
    # Create or get session
    session = await session_manager.get_or_create_session(phone_number)
```

### Step 2: User Creation (First Time)
```python
# src/models/database.py
user = await User.find_one(User.phone_number == phone_number)
if not user:
    user = User(
        phone_number=phone_number,
        mem0_user_id=phone_number,  # Same as phone for consistency
        created_at=datetime.utcnow(),
        last_active=datetime.utcnow()
    )
    await user.save()
```

## 2. Conversation Processing & Memory Storage

### Step 1: Bot Processes Message
```python
# src/core/openai_manager.py
response = await openai_manager.get_completion(
    messages=conversation_history,
    user_context=session_data
)
```

### Step 2: Store in Mem0 with Custom Prompts
```python
# src/services/personalization_service.py
async def process_conversation(self, phone_number, user_message, bot_response):
    # Store conversation in Mem0
    memory_id = await self.mem0_manager.add_conversation_memory(
        user_id=phone_number,
        user_message=user_message,
        bot_response=bot_response,
        metadata={
            "timestamp": datetime.utcnow(),
            "session_id": session.get("session_id"),
            "interaction_type": "chat"
        }
    )
```

### Step 3: Detailed Mem0 Message Processing

#### 3.1: Initial Message Storage
```python
# src/memory/mem0_manager.py
async def add_conversation_memory(self, user_id, user_message, bot_response, metadata):
    # Step 1: Format the conversation
    formatted_memory = f"User: {user_message}\nAssistant: {bot_response}"
    
    # Step 2: Add to Mem0 with metadata
    result = self.memory.add(
        formatted_memory,
        user_id=user_id,
        metadata={
            **metadata,
            "type": "conversation",
            "timestamp": datetime.utcnow().isoformat()
        }
    )
    return result
```

#### 3.2: Mem0's Internal Processing Pipeline

```python
# What happens inside Mem0 when a message is added:

# 1. Raw Memory Storage
memory = {
    "id": "mem_xyz123",
    "user_id": "+919876543210",
    "text": "User: My name is Priya and I like cotton sarees\nAssistant: Nice to meet you Priya!",
    "metadata": {"type": "conversation", "timestamp": "2024-01-15T10:30:00"}
}

# 2. Custom Prompt Processing
# Mem0 applies each custom prompt to extract specific information:

custom_prompts = {
    "user_info": """
    Extract personal information from this conversation:
    - Name
    - Email
    - Phone
    - Location/City
    - Age
    - Profession
    Only extract explicitly mentioned information.
    
    Conversation: {memory_text}
    """,
    
    "style_preferences": """
    Extract fashion and style preferences:
    - Preferred colors
    - Favorite brands
    - Preferred fabrics
    - Style types (casual, formal, ethnic)
    - Size preferences
    
    Conversation: {memory_text}
    """,
    
    "buying_patterns": """
    Extract shopping and buying patterns:
    - Budget range
    - Price sensitivity
    - Shopping frequency
    - Preferred categories
    - Purchase occasions
    
    Conversation: {memory_text}
    """,
    
    "sentiment_analysis": """
    Analyze the emotional tone and satisfaction:
    - Customer satisfaction level
    - Emotional state
    - Urgency level
    - Trust indicators
    
    Conversation: {memory_text}
    """
}

# 3. Fact Extraction Results
extracted_facts = {
    "user_info": {
        "name": "Priya",
        "preferences": ["cotton", "sarees"]
    },
    "style_preferences": {
        "fabric_preferences": ["cotton"],
        "clothing_types": ["sarees"]
    }
}

# 4. Embedding Generation
# Mem0 generates embeddings for semantic search
embeddings = openai.embeddings.create(
    input=memory_text,
    model="text-embedding-ada-002"
)
# Results in 1536-dimensional vector

# 5. Storage in Qdrant Vector Database
qdrant_client.upsert(
    collection_name="memories",
    points=[
        {
            "id": memory_id,
            "vector": embeddings.data[0].embedding,
            "payload": {
                "user_id": user_id,
                "text": memory_text,
                "facts": extracted_facts,
                "metadata": metadata
            }
        }
    ]
)
```

#### 3.3: Memory Categorization and Indexing

```python
# Mem0 categorizes memories for efficient retrieval:

memory_categories = {
    "personal_info": ["name", "email", "location", "age"],
    "preferences": ["color", "style", "brand", "fabric"],
    "transactions": ["order", "payment", "delivery"],
    "feedback": ["complaint", "suggestion", "review"],
    "queries": ["availability", "price", "size", "features"]
}

# Each memory is tagged with relevant categories
memory_tags = analyze_memory_categories(memory_text)
# Example result: ["personal_info", "preferences"]
```

#### 3.4: Memory Retrieval Process

```python
# When querying memories for context:

async def get_user_context(self, user_id, query=None, limit=20):
    if query:
        # Semantic search using embeddings
        query_embedding = generate_embedding(query)
        
        # Search in Qdrant for similar memories
        search_results = qdrant_client.search(
            collection_name="memories",
            query_vector=query_embedding,
            filter={
                "must": [
                    {"key": "user_id", "match": {"value": user_id}}
                ]
            },
            limit=limit
        )
        
        # Results ranked by relevance
        relevant_memories = [
            {
                "text": hit.payload["text"],
                "facts": hit.payload["facts"],
                "score": hit.score
            }
            for hit in search_results
        ]
    else:
        # Get all memories for user
        all_memories = self.memory.get_all(user_id=user_id)
    
    # Aggregate facts from memories
    aggregated_context = {
        "preferences": merge_preferences(relevant_memories),
        "personal_info": merge_personal_info(relevant_memories),
        "behavioral_patterns": analyze_patterns(relevant_memories)
    }
    
    return aggregated_context
```

#### 3.5: Custom Prompt Configuration

```python
# src/core/mem0_custom_config.py
def get_custom_prompts():
    return {
        "user_info": {
            "prompt": USER_INFO_EXTRACTION_PROMPT,
            "output_format": "json",
            "model": "gpt-3.5-turbo",
            "temperature": 0.1
        },
        "style_preferences": {
            "prompt": STYLE_PREFERENCE_PROMPT,
            "output_format": "json",
            "model": "gpt-3.5-turbo",
            "temperature": 0.1
        },
        "buying_patterns": {
            "prompt": BUYING_PATTERN_PROMPT,
            "output_format": "json",
            "model": "gpt-3.5-turbo",
            "temperature": 0.1
        },
        "product_interactions": {
            "prompt": PRODUCT_INTERACTION_PROMPT,
            "output_format": "json",
            "model": "gpt-3.5-turbo",
            "temperature": 0.1
        }
    }
```

#### 3.6: Real Example of Message Processing

**User Message**: "Hi, I'm Priya from Mumbai. I'm looking for cotton sarees under 3000 rupees for daily wear"

**Mem0 Processing Steps**:

1. **Storage**: Raw message stored with timestamp
2. **Embedding**: Creates vector representation for semantic search
3. **Fact Extraction** using custom prompts:
   - User Info: `{"name": "Priya", "location": "Mumbai"}`
   - Style Preferences: `{"fabric": ["cotton"], "clothing_type": ["sarees"], "occasion": ["daily wear"]}`
   - Buying Patterns: `{"budget": {"max": 3000}, "price_sensitivity": "high"}`
4. **Categorization**: Tagged as ["personal_info", "preferences", "buying_patterns", "query"]
5. **Indexing**: Stored in Qdrant with all extracted metadata

**Future Retrieval**: When Priya asks "Show me some options", Mem0 can instantly retrieve:
- Her name and location
- Her preference for cotton sarees
- Her budget constraint of 3000 rupees
- Her intended use (daily wear)

This context is then used to provide personalized recommendations.

## 3. Real-Time MongoDB Sync Flow

### Step 1: Trigger Real-Time Sync
```python
# src/services/personalization_service.py
if memory_id:
    # Immediately sync to MongoDB
    sync_result = await self.sync_service.real_time_update(
        phone_number=phone_number,
        new_memory=f"{user_message} | {bot_response}",
        memory_type="conversation"
    )
```

### Step 2: LLM Extraction for Quick Updates
```python
# src/services/mem0_mongodb_sync.py
async def real_time_update(self, phone_number, new_memory, memory_type):
    # Use LLM to extract specific facts
    if "@" in new_memory:
        email = await self.parser.extract_single_fact(new_memory, "email")
        if email:
            user.email = email
            await user.save()
    
    if "budget" in new_memory.lower():
        budget = await self.parser.extract_single_fact(new_memory, "budget")
        if budget:
            profile.buying_patterns["preferred_price_range"] = budget
            await profile.save()
```

## 4. Comprehensive Batch Sync Flow

### Step 1: Scheduled Batch Sync (Every 30 minutes)
```python
# src/services/personalization_service.py
async def start_background_sync(self, interval_minutes=30):
    while True:
        results = await self.sync_service.batch_sync_all_users(limit=50)
        await asyncio.sleep(interval_minutes * 60)
```

### Step 2: Fetch All Memories from Mem0
```python
# src/services/mem0_mongodb_sync.py
async def sync_user_memories(self, phone_number):
    # Get all memories from Mem0/Qdrant
    memories = self.mem0_manager.get_memories(
        user_id=phone_number,
        limit=100
    )
    
    # Example memories returned:
    [
        {"memory": "My name is Priya Sharma", "created_at": "2024-01-10"},
        {"memory": "I prefer cotton sarees in blue and green", "created_at": "2024-01-11"},
        {"memory": "My budget is around 3000-5000 rupees", "created_at": "2024-01-12"},
        {"memory": "I love brands like FabIndia and Biba", "created_at": "2024-01-13"}
    ]
```

### Step 3: LLM-Based Comprehensive Extraction
```python
# src/core/llm_memory_parser.py
async def parse_memories(self, memories, phone_number):
    # Send to GPT-4 with structured extraction prompt
    response = await openai.chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=[
            {"role": "system", "content": EXTRACTION_PROMPT},
            {"role": "user", "content": format_memories(memories)}
        ],
        response_format={"type": "json_object"}
    )
    
    # Returns structured data:
    {
        "personal_info": {
            "full_name": "Priya Sharma",
            "email": null,
            "location": null
        },
        "style_preferences": {
            "preferred_colors": ["blue", "green"],
            "fabric_preferences": ["cotton"],
            "style_types": ["traditional", "ethnic"]
        },
        "buying_patterns": {
            "preferred_price_range": {"min": 3000, "max": 5000},
            "budget_consciousness": "medium"
        },
        "segments": ["price_sensitive", "brand_loyal"],
        "ai_insights": {
            "personality_traits": ["quality-conscious", "traditional"],
            "price_sensitivity": "medium"
        }
    }
```

### Step 4: Update MongoDB Collections
```python
# src/services/mem0_mongodb_sync.py
async def _update_customer_profile(self, user, phone_number, extracted_data):
    # Find or create CustomerProfile
    profile = await CustomerProfile.find_one(
        CustomerProfile.phone_number == phone_number
    )
    
    if not profile:
        profile = CustomerProfile(
            user=user,
            phone_number=phone_number
        )
    
    # Update all fields
    profile.personal_info.update(extracted_data["personal_info"])
    profile.style_preferences = extracted_data["style_preferences"]
    profile.buying_patterns = extracted_data["buying_patterns"]
    profile.segments = extracted_data["segments"]
    profile.ai_insights = extracted_data["ai_insights"]
    
    # Update sync metadata
    profile.mem0_sync = {
        "last_sync": datetime.utcnow(),
        "memories_count": len(memories),
        "sync_status": "completed"
    }
    
    await profile.save()
```

## 5. Data Retrieval Flow

### For Bot Conversations
```python
# src/services/personalization_service.py
async def get_personalized_context(self, phone_number):
    # Get from Mem0 (fast, vector search)
    context = await self.mem0_manager.get_user_context(
        user_id=phone_number,
        query=current_message,
        limit=20
    )
    
    # Returns relevant memories based on current context
    return {
        "preferences": context["preferences"],
        "behavioral_patterns": context["behavioral_patterns"],
        "recommendations": generate_recommendations(context)
    }
```

### For Analytics & Dashboards
```python
# Direct MongoDB queries
async def get_customer_segments():
    # Get all VIP customers
    vip_customers = await CustomerProfile.find(
        {"segments": {"$in": ["vip"]}}
    ).to_list()
    
    # Get customers by location
    mumbai_customers = await CustomerProfile.find(
        {"personal_info.city": "Mumbai"}
    ).to_list()
    
    # Get high-value customers
    high_value = await CustomerProfile.find(
        {"buying_patterns.average_order_value": {"$gt": 5000}}
    ).to_list()
```

## 6. Complete Data Flow Example

### User Journey:
1. **First Message**: "Hi, I'm looking for clothes"
   - Creates User in MongoDB
   - Creates session in Redis
   - Stores in Mem0

2. **Second Message**: "My name is Priya, I like cotton sarees"
   - Mem0 extracts: name="Priya", preference="cotton sarees"
   - Real-time sync updates User.name = "Priya"
   - Creates CustomerProfile with style preference

3. **Third Message**: "My budget is around 3000 rupees"
   - Mem0 stores budget information
   - Real-time sync updates buying_patterns.preferred_price_range

4. **After 30 minutes**: Batch sync runs
   - Fetches all 3 memories
   - LLM analyzes complete conversation
   - Identifies segment: "price_sensitive"
   - Updates complete profile with insights

5. **Next Conversation**: 
   - Bot loads personalized context from Mem0
   - Has access to all preferences and patterns
   - Provides personalized recommendations

## 7. Database Schema Relationships

```
MongoDB Collections:

users (Collection)
├── phone_number (unique)
├── name
├── email
├── last_active
├── total_orders
├── has_profile
└── mem0_user_id

customer_profiles (Collection)
├── user (Link to User)
├── phone_number (unique)
├── personal_info
│   ├── full_name
│   ├── email
│   ├── location
│   └── profession
├── style_preferences
│   ├── preferred_colors[]
│   ├── favorite_brands[]
│   └── fabric_preferences[]
├── buying_patterns
│   ├── preferred_price_range
│   └── budget_consciousness
├── segments[]
├── ai_insights
│   ├── personality_traits[]
│   └── price_sensitivity
└── mem0_sync
    ├── last_sync
    └── memories_count

Qdrant/Mem0 Storage:
├── Raw memories (text)
├── Embeddings (vectors)
├── Extracted facts
└── Metadata
```

## 8. Benefits of This Architecture

1. **Real-time Personalization**: Mem0 provides instant access to relevant memories
2. **Rich Analytics**: MongoDB provides structured data for business intelligence
3. **Scalability**: Async processing handles high volume
4. **Flexibility**: LLM extraction adapts to any conversation style
5. **No Data Loss**: Raw memories in Mem0, structured data in MongoDB

## 9. Key Integration Points

1. **After Each Message**: Real-time sync for critical data (name, email)
2. **Every 30 Minutes**: Comprehensive batch sync for all users
3. **On Profile Request**: Load from Mem0 for speed
4. **For Analytics**: Query MongoDB for structured insights

This dual-storage approach gives you the best of both worlds: fast AI-powered retrieval from Mem0 and structured analytics from MongoDB.

## 10. Mem0 Memory Consolidation and Deduplication

### Memory Deduplication Process

```python
# Mem0 automatically handles duplicate information:

# Example: User mentions name multiple times
Memory 1: "Hi, I'm Priya"
Memory 2: "My name is Priya Sharma"
Memory 3: "This is Priya again"

# Mem0 consolidates to:
Consolidated Fact: {
    "name": "Priya Sharma",  # Most complete version
    "confidence": 1.0,
    "sources": 3
}
```

### Memory Update and Conflict Resolution

```python
# When conflicting information is detected:

# Day 1: "My budget is around 2000 rupees"
# Day 7: "I can now spend up to 5000 rupees"

# Mem0's resolution:
{
    "budget": {
        "current": 5000,
        "previous": 2000,
        "updated_at": "2024-01-07",
        "change_detected": true
    }
}

# This triggers MongoDB update:
profile.buying_patterns["preferred_price_range"] = {"min": 0, "max": 5000}
profile.ai_insights["budget_evolution"] = "increasing"
```

### Memory Aging and Relevance

```python
# Mem0 considers recency and frequency:

def calculate_memory_relevance(memory):
    age_factor = calculate_age_decay(memory.created_at)
    frequency_factor = memory.access_count / total_accesses
    confidence_factor = memory.extraction_confidence
    
    relevance_score = (
        0.4 * age_factor +
        0.3 * frequency_factor +
        0.3 * confidence_factor
    )
    return relevance_score

# Memories are ranked by relevance during retrieval
```

## 11. Complete Example: Multi-Session User Journey

### Session 1: Initial Introduction
```
User: "Hi, I'm looking for some clothes"
Bot: "Hello! I'd be happy to help you find clothes. What type are you looking for?"
User: "I need formal shirts for office, my name is Rahul"

Mem0 Extraction:
- name: "Rahul"
- clothing_need: "formal shirts"
- occasion: "office"

MongoDB Update (Real-time):
- User.name = "Rahul"
- CustomerProfile created
```

### Session 2: More Details (Next Day)
```
User: "Hi, this is Rahul again"
Bot: "Welcome back Rahul! Still looking for formal shirts?"
User: "Yes, I prefer blue and white colors, budget around 1500"

Mem0 Extraction:
- Recognizes returning user
- color_preference: ["blue", "white"]
- budget: 1500
- category_confirmation: "formal shirts"

MongoDB Update (Real-time):
- style_preferences.preferred_colors = ["blue", "white"]
- buying_patterns.preferred_price_range = {"max": 1500}
```

### Session 3: Purchase Intent (Week Later)
```
User: "Show me those blue shirts we discussed"
Bot: [Mem0 retrieves context] "Here are blue formal shirts under 1500 rupees"
User: "I like the Arrow brand one"

Mem0 Processing:
- Semantic search finds "blue shirts" + "1500 budget" memories
- Records brand preference: "Arrow"
- Increases engagement score

MongoDB Batch Sync:
- segments: ["brand_conscious", "repeat_visitor"]
- style_preferences.favorite_brands = ["Arrow"]
- ai_insights.decision_making_style = "deliberate"
```

### Analytics Query Result:
```sql
// MongoDB aggregation
db.customer_profiles.aggregate([
    {$match: {"segments": "brand_conscious"}},
    {$group: {
        _id: "$style_preferences.favorite_brands",
        count: {$sum: 1},
        avg_budget: {$avg: "$buying_patterns.preferred_price_range.max"}
    }}
])

// Result: Arrow brand preferred by 23% of brand-conscious customers
// Average budget: 1800 rupees
```

This complete flow shows how Mem0 and MongoDB work together to provide both real-time personalization and long-term analytics.