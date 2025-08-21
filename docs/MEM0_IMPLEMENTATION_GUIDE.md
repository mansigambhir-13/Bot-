# Mem0 Custom Prompts Implementation Guide

## Overview

We have implemented a system where Mem0 handles ALL data extraction from WhatsApp conversations using custom LLM prompts, eliminating the need for code-based extraction like ProfileExtractor.

## What Changed

### 1. **Mem0 Configuration** (`/src/core/mem0_config.py`)
- Now imports custom prompts from `mem0_custom_config.py`
- Adds prompts to Mem0 configuration:
```python
config = {
    ...
    "custom_fact_extraction_prompt": CUSTOM_FACT_EXTRACTION_PROMPT,
    "custom_update_memory_prompt": CUSTOM_UPDATE_MEMORY_PROMPT,
    ...
}
```

### 2. **PersonalizationService** (`/src/services/personalization_service.py`)
- Removed ProfileExtractor dependency
- Simplified `process_conversation()` - just sends messages to Mem0
- Removed manual extraction methods
- All intelligence now in Mem0 prompts

## How It Works

### Data Flow

```
WhatsApp Message: "Hi, I'm Priya. Show me blue kurtis in size M under 2000"
    ↓
PersonalizationService.process_conversation()
    ↓
Mem0Manager.add_conversation_memory()
    ↓
Mem0 applies CUSTOM_FACT_EXTRACTION_PROMPT
    ↓
Extracts facts:
    - "Customer name: Priya"
    - "Prefers blue color"
    - "Wears size M in kurtis"
    - "Budget preference: under 2000 rupees"
    - "Interested in kurtis"
    ↓
Mem0 applies CUSTOM_UPDATE_MEMORY_PROMPT
    ↓
Updates user profile (ADD/UPDATE/DELETE logic)
    ↓
Facts stored in Qdrant vector DB
```

### Example Conversation Processing

```python
# When a WhatsApp message arrives:
await personalization_service.process_conversation(
    phone_number="+919876543210",
    user_message="I love cotton dresses and usually shop in the evenings",
    bot_response="Great! I'll show you our cotton dress collection",
    metadata={"channel": "whatsapp"}
)

# Mem0 automatically extracts:
# - "Material preference: cotton"
# - "Interested in dresses"
# - "Preferred shopping time: evenings"
```

## Custom Prompts Capabilities

### Fact Extraction Prompt
Extracts:
1. Personal information (name, email, location)
2. Product preferences (colors, sizes, brands, materials)
3. Shopping behavior (budget, frequency, decision patterns)
4. Purchase history
5. Communication preferences
6. Behavioral patterns
7. Segmentation indicators

### Update Memory Prompt
Manages:
- **ADD**: New information not in memory
- **UPDATE**: Enhance existing information
- **DELETE**: Remove contradictions
- **NONE**: Skip redundant information

## Benefits

1. **No Code Maintenance**: Update prompts instead of regex patterns
2. **Better Understanding**: LLM understands context and nuance
3. **Flexible Extraction**: Handles variations in language
4. **Unified System**: Single source of intelligence
5. **Easy Updates**: Modify prompts without changing code

## Testing the Implementation

```python
# Test message examples
test_messages = [
    "My name is Priya Sharma",
    "I prefer medium size",
    "Looking for something under 3000",
    "I love sustainable fashion brands",
    "Can you deliver to MG Road, Bangalore?",
    "I usually buy from Zara and H&M"
]

# Each message will be processed by Mem0 and facts extracted automatically
for msg in test_messages:
    await process_conversation(phone_number, msg, bot_response)
```

## Monitoring Extraction

Check what Mem0 extracted:
```python
# Get all memories for a user
context = await mem0_manager.get_user_context(phone_number)

# View extracted preferences
print(context["preferences"])

# View behavioral patterns
print(context["behavioral_patterns"])
```

## Future Enhancements

1. **Sync to MongoDB**: Extracted data can be synced to structured database
2. **Multi-language Support**: Add examples in Hindi, regional languages
3. **Domain-specific Extraction**: Enhance prompts for fashion-specific terms
4. **Confidence Scoring**: Add confidence levels to extracted facts

## Conclusion

The system now relies entirely on Mem0's LLM-based extraction, providing superior understanding of customer conversations without maintaining complex regex patterns or extraction code.