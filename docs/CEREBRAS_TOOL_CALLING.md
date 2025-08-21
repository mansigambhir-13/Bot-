# Cerebras Tool Calling Implementation

Since Cerebras doesn't support OpenAI's function/tool calling format natively, we've implemented a text-based tool calling system that maintains compatibility with the existing MCP tools.

## How It Works

### 1. Tool Description in System Prompt
When tools are available, they're automatically added to the system prompt in a human-readable format:

```
Available tools:

- get_cloth_product: Search and retrieve clothes from the catalog
  Parameters:
  - category (string): Category to filter by
  - max_results (integer): Maximum results to return

- virtual_tryon: Generate virtual try-on image
  Parameters:
  - cloth_id (string) [REQUIRED]: ID of the clothing item
  - user_image_url (string) [REQUIRED]: URL of user's photo
```

### 2. Model Response Format
The model is instructed to use this exact format when calling tools:

```xml
<tool_use>
tool_name: get_cloth_product
arguments: {"category": "shirts", "max_results": 5}
</tool_use>
```

### 3. Response Parsing
The `_parse_tool_calls_from_text()` method extracts tool calls using regex:
- Finds all `<tool_use>` blocks
- Extracts tool name and JSON arguments
- Creates OpenAI-compatible tool call objects

### 4. Tool Execution
Tool execution remains unchanged - the same MCP tools are called with the parsed arguments.

## Example Conversation

**User**: "Show me some shirts"

**Cerebras Response**:
```
I'll help you find some shirts from our catalog.

<tool_use>
tool_name: get_cloth_product
arguments: {"category": "shirts", "max_results": 10}
</tool_use>
```

**System**: Executes `get_cloth_product` tool and returns results

**Cerebras Response**:
```
Here are the available shirts:

1. Cotton Blue Shirt
   - Price: ₹999
   - Sizes: S, M, L, XL

2. Formal White Shirt
   - Price: ₹1,299
   - Sizes: M, L, XL
...
```

## Multiple Tool Calls

The system supports multiple tool calls in a single response:

```
Let me search for shirts and then help you try one on.

<tool_use>
tool_name: get_cloth_product
arguments: {"category": "shirts", "max_results": 5}
</tool_use>

After you select a shirt, I can use this tool:

<tool_use>
tool_name: get_user_session
arguments: {"phone_number": "+919999999999"}
</tool_use>
```

## Error Handling

If tool parsing fails:
1. The response is treated as regular text
2. No tools are executed
3. The conversation continues normally

## Performance Impact

- **Minimal overhead**: Regex parsing is fast
- **No extra API calls**: Tool descriptions are included in the initial prompt
- **Same execution path**: Once parsed, tools execute identically to OpenAI

## Debugging

Enable debug logging to see tool parsing:
```python
import logging
logging.getLogger("src.mcp.clothing_mcp_client").setLevel(logging.DEBUG)
```

This will show:
- Tool descriptions added to prompt
- Parsed tool calls
- Execution results

## Limitations

1. **No type validation**: The model must format JSON correctly
2. **No streaming tool calls**: All tools must be in the initial response
3. **Manual retry needed**: If JSON is malformed, user must retry

## Future Improvements

1. **Better error messages**: Guide the model when JSON parsing fails
2. **Type inference**: Automatically convert string numbers to integers
3. **Streaming support**: Parse tool calls as they stream in