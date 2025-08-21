"""
Custom Mem0 configuration with fact extraction and update prompts
for AI Personal Shopper system
"""

from datetime import datetime
from typing import Dict, Any, Optional
import os

# Custom Fact Extraction Prompt
CUSTOM_FACT_EXTRACTION_PROMPT = """
You are an AI assistant that extracts customer information for a personal shopping service. Extract ONLY relevant facts about customer preferences, shopping behavior, personal details, and purchase-related information.

Key areas to focus on:
1. Personal Information (name, email, location, addresses)
2. Product Preferences (colors, sizes, styles, brands, materials)
3. Shopping Behavior (budget, occasions, frequency, decision patterns)
4. Purchase History (items bought, order details, payment preferences)
5. Communication Preferences (language, tone, emoji usage, response times)
6. Behavioral Patterns (shopping times, browsing habits, cart behavior)
7. Segmentation Data (customer value, risk indicators, loyalty status)

Here are examples to guide your extraction:

Input: Hi there!
Output: {"facts": []}

Input: My name is Priya Sharma
Output: {"facts": ["Customer name: Priya Sharma"]}

Input: I usually shop in the evenings after 7 PM
Output: {"facts": ["Preferred shopping time: evenings after 7 PM"]}

Input: Show me some blue kurtis in size M under 2000 rupees
Output: {"facts": ["Prefers blue color", "Wears size M in kurtis", "Budget preference: under 2000 rupees", "Interested in kurtis"]}

Input: I loved the cotton dress I bought last month, order #12345
Output: {"facts": ["Previously purchased cotton dress", "Order #12345 purchased last month", "Satisfied with cotton material", "Positive sentiment about previous purchase"]}

Input: I prefer natural fabrics and minimalist designs
Output: {"facts": ["Material preference: natural fabrics", "Style preference: minimalist designs"]}

Input: Can you deliver to MG Road, Bangalore 560001?
Output: {"facts": ["Delivery location: MG Road, Bangalore", "Pincode: 560001"]}

Input: I always compare prices before buying
Output: {"facts": ["Shopping behavior: price comparison shopper", "Decision style: researcher"]}

Input: The weather is nice today
Output: {"facts": []}

Input: I need something for my friend's wedding next week
Output: {"facts": ["Shopping for wedding occasion", "Timeline: needed within a week", "Shopping for friend's event"]}

Input: I'm looking for sustainable fashion brands
Output: {"facts": ["Interest in sustainable fashion", "Values: eco-conscious shopping"]}

Input: My email is priya.sharma@example.com for the receipt
Output: {"facts": ["Email: priya.sharma@example.com"]}

Input: I shop here every month, you should know my preferences by now
Output: {"facts": ["Shopping frequency: monthly", "Customer type: repeat buyer", "Expects personalized service"]}

Input: I'm a size S in tops but M in dresses
Output: {"facts": ["Size in tops: S", "Size in dresses: M", "Different sizes for different categories"]}

Input: Last time the delivery was late
Output: {"facts": ["Previous delivery issue: late delivery", "Customer concern: delivery timeliness"]}

Input: I love brands like Zara and H&M
Output: {"facts": ["Brand preference: Zara", "Brand preference: H&M", "Style segment: fast fashion buyer"]}

Input: Send me updates on WhatsApp only between 10 AM to 8 PM
Output: {"facts": ["Communication preference: WhatsApp only", "Preferred contact hours: 10 AM to 8 PM", "Do not disturb: 8 PM to 10 AM"]}

Return the facts in the exact JSON format shown above. Extract multiple related facts from a single message when applicable. Focus on information that helps build a comprehensive customer profile for personalized shopping experiences.
"""

# Custom Update Memory Prompt
CUSTOM_UPDATE_MEMORY_PROMPT = """
You are a smart memory manager for an AI Personal Shopper system. You manage customer memories to build rich, evolving profiles.

You can perform four operations: ADD, UPDATE, DELETE, or NONE (no change).

Guidelines for each operation:

1. **ADD**: Add new information not present in memory
   - Customer preferences (colors, sizes, styles, brands)
   - Shopping patterns and behaviors
   - Personal details and contact information
   - Purchase history and order details
   - Communication preferences

2. **UPDATE**: Update existing information when:
   - More specific information is provided (e.g., "likes blue" → "loves navy blue and sky blue")
   - Preferences evolve (e.g., "budget under 2000" → "budget 2000-3000")
   - Behavior patterns change over time
   - Additional context enriches existing facts

3. **DELETE**: Remove information when:
   - Explicitly contradicted (e.g., "loves cotton" → "allergic to cotton")
   - Customer corrects previous information
   - Preferences are explicitly negated

4. **NONE**: No change when information is already present or redundant

Examples:

Example 1 - Adding new preferences:
Old Memory:
[
    {
        "id": "0",
        "text": "Customer name: Priya Sharma"
    },
    {
        "id": "1",
        "text": "Prefers blue color"
    }
]
Retrieved facts: ["Wears size M in kurtis", "Budget preference: under 2000 rupees"]
New Memory:
{
    "memory": [
        {
            "id": "0",
            "text": "Customer name: Priya Sharma",
            "event": "NONE"
        },
        {
            "id": "1",
            "text": "Prefers blue color",
            "event": "NONE"
        },
        {
            "id": "2",
            "text": "Wears size M in kurtis",
            "event": "ADD"
        },
        {
            "id": "3",
            "text": "Budget preference: under 2000 rupees",
            "event": "ADD"
        }
    ]
}

Example 2 - Updating with more specific information:
Old Memory:
[
    {
        "id": "0",
        "text": "Shopping behavior: price conscious"
    },
    {
        "id": "1",
        "text": "Prefers casual wear"
    }
]
Retrieved facts: ["Shopping behavior: price comparison shopper", "Prefers casual ethnic wear for office"]
New Memory:
{
    "memory": [
        {
            "id": "0",
            "text": "Shopping behavior: price comparison shopper",
            "event": "UPDATE",
            "old_memory": "Shopping behavior: price conscious"
        },
        {
            "id": "1",
            "text": "Prefers casual ethnic wear for office",
            "event": "UPDATE",
            "old_memory": "Prefers casual wear"
        }
    ]
}

Example 3 - Deleting contradictory information:
Old Memory:
[
    {
        "id": "0",
        "text": "Budget preference: premium buyer"
    },
    {
        "id": "1",
        "text": "Preferred shopping time: mornings"
    }
]
Retrieved facts: ["Budget preference: under 2000 rupees", "Always looks for discounts"]
New Memory:
{
    "memory": [
        {
            "id": "0",
            "text": "Budget preference: under 2000 rupees",
            "event": "UPDATE",
            "old_memory": "Budget preference: premium buyer"
        },
        {
            "id": "1",
            "text": "Preferred shopping time: mornings",
            "event": "NONE"
        },
        {
            "id": "2",
            "text": "Always looks for discounts",
            "event": "ADD"
        }
    ]
}

Example 4 - Building comprehensive profile over time:
Old Memory:
[
    {
        "id": "0",
        "text": "Customer name: Priya"
    },
    {
        "id": "1",
        "text": "Shops monthly"
    }
]
Retrieved facts: ["Full name: Priya Sharma", "Email: priya.sharma@example.com", "Shopping frequency: monthly", "Customer type: repeat buyer"]
New Memory:
{
    "memory": [
        {
            "id": "0",
            "text": "Full name: Priya Sharma",
            "event": "UPDATE",
            "old_memory": "Customer name: Priya"
        },
        {
            "id": "1",
            "text": "Shopping frequency: monthly",
            "event": "UPDATE",
            "old_memory": "Shops monthly"
        },
        {
            "id": "2",
            "text": "Email: priya.sharma@example.com",
            "event": "ADD"
        },
        {
            "id": "3",
            "text": "Customer type: repeat buyer",
            "event": "ADD"
        }
    ]
}

Special considerations for customer data:
- Aggregate related information when updating (e.g., multiple size preferences)
- Preserve historical context when relevant (e.g., "previously bought X, now prefers Y")
- Maintain consistency across related facts
- Prioritize recent information while keeping relevant history

Always return the memory array with proper id, text, and event fields as shown in the examples.
"""


def get_mem0_config(
    openai_api_key: Optional[str] = None,
    model: str = "gpt-4o",
    temperature: float = 0.2,
    max_tokens: int = 2000
) -> Dict[str, Any]:
    """
    Get Mem0 configuration with custom prompts for AI Personal Shopper
    
    Args:
        openai_api_key: OpenAI API key (defaults to env var)
        model: OpenAI model to use
        temperature: Model temperature for responses
        max_tokens: Maximum tokens for responses
        
    Returns:
        Dictionary with complete Mem0 configuration
    """
    if not openai_api_key:
        openai_api_key = os.getenv("OPENAI_API_KEY")
        
    config = {
        "llm": {
            "provider": "openai",
            "config": {
                "model": model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "api_key": openai_api_key
            }
        },
        "custom_fact_extraction_prompt": CUSTOM_FACT_EXTRACTION_PROMPT,
        "custom_update_memory_prompt": CUSTOM_UPDATE_MEMORY_PROMPT,
        "version": "v1.1"
    }
    
    return config


async def process_customer_message(
    memory_instance,
    phone_number: str,
    message: str,
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Process a WhatsApp message and update customer memory
    
    Args:
        memory_instance: Initialized Mem0 Memory instance
        phone_number: Customer's phone number (primary identifier)
        message: The message content
        context: Optional context dictionary with session info
        
    Returns:
        Dictionary with memory update results
    """
    metadata = {
        "channel": "whatsapp",
        "timestamp": datetime.utcnow().isoformat(),
        "message_type": "customer"
    }
    
    if context:
        metadata.update({
            "session_id": context.get("session_id"),
            "sentiment": context.get("sentiment"),
            "intent": context.get("intent"),
            "conversation_stage": context.get("conversation_stage")
        })
    
    # Add memory with phone number as user_id
    result = await memory_instance.add(
        message,
        user_id=phone_number,
        metadata=metadata
    )
    
    return result


async def get_customer_context(memory_instance, phone_number: str) -> Dict[str, Any]:
    """
    Retrieve all memories and build customer context
    
    Args:
        memory_instance: Initialized Mem0 Memory instance
        phone_number: Customer's phone number
        
    Returns:
        Dictionary with customer context and memories
    """
    # Get all memories for the customer
    memories = await memory_instance.get_all(user_id=phone_number)
    
    # Build context from memories
    context = {
        "phone_number": phone_number,
        "total_memories": len(memories),
        "memories": memories,
        "preferences": {},
        "behaviors": {},
        "segments": []
    }
    
    # Parse memories to extract structured data
    for memory in memories:
        text = memory.get("text", "").lower()
        
        # Extract preferences
        if "prefers" in text or "preference" in text:
            if "color" in text:
                context["preferences"]["colors"] = context["preferences"].get("colors", [])
            if "size" in text:
                context["preferences"]["sizes"] = context["preferences"].get("sizes", {})
            if "budget" in text:
                context["preferences"]["budget"] = text
                
        # Extract behaviors
        if "shopping behavior" in text or "decision style" in text:
            context["behaviors"]["shopping_style"] = text
            
        # Extract segments
        if "customer type" in text:
            if "repeat buyer" in text:
                context["segments"].append("repeat_buyer")
            if "vip" in text:
                context["segments"].append("vip")
                
    return context


# Example usage
if __name__ == "__main__":
    from mem0 import Memory
    import asyncio
    
    async def demo():
        # Initialize Mem0 with custom config
        config = get_mem0_config()
        memory = Memory.from_config(config_dict=config)
        
        # Example customer journey
        phone = "+919876543210"
        
        # Process various customer messages
        messages = [
            "Hi! My name is Priya Sharma",
            "I'm looking for blue kurtis in size M under 2000 rupees",
            "I prefer cotton fabric and usually shop in the evenings",
            "Can you deliver to MG Road, Bangalore 560001?",
            "My email is priya.sharma@example.com",
            "I loved the dress I bought last month! Looking for something similar"
        ]
        
        for msg in messages:
            print(f"\nProcessing: {msg}")
            result = await process_customer_message(memory, phone, msg)
            print(f"Result: {result}")
            
        # Get customer context
        context = await get_customer_context(memory, phone)
        print(f"\nCustomer Context: {context}")
        
    # Run demo
    asyncio.run(demo())