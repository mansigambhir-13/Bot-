# Personalization Performance Fix

## Problem
The personalization loading was taking 5+ seconds due to synchronous blocking calls to the Mem0 API within async functions, causing the entire event loop to block.

## Root Causes

1. **Synchronous Mem0 API Calls**: The Mem0 Python SDK uses synchronous methods (`memory.search()`, `memory.get_all()`, `memory.add()`) which block the async event loop
2. **Double Loading**: `get_personalization_summary()` was calling `get_user_context()` again with limit=50, causing duplicate API calls
3. **No Concurrent Execution**: All operations were sequential, not taking advantage of async capabilities

## Solutions Implemented

### 1. Thread Pool Executor for Synchronous Calls

Added a `ThreadPoolExecutor` to run synchronous Mem0 operations in separate threads:

```python
# In Mem0Manager.__init__
self._executor = ThreadPoolExecutor(max_workers=3)

# Converting synchronous calls to async
memories = await loop.run_in_executor(
    self._executor,
    lambda: self.memory.search(query=query, user_id=user_id, limit=limit)
)
```

### 2. Eliminated Double Loading

Modified `get_personalization_summary()` to accept an optional context parameter:

```python
async def get_personalization_summary(self, user_id: str, context: Optional[Dict[str, Any]] = None):
    if context is None:
        context = await self.get_user_context(user_id, limit=50)
```

### 3. Added Performance Monitoring

Added detailed timing logs throughout the personalization pipeline:

```python
context_start = time.time()
context = await self.mem0_manager.get_user_context(...)
context_time = time.time() - context_start
logger.info(f"get_user_context took {context_time:.3f}s")
```

### 4. Optional Personalization Loading

Added a parameter to control when personalization is loaded:

```python
async def get_session(self, phone_number: str, load_personalization: bool = False):
    # Only loads personalization if explicitly requested
```

### 5. Background Loading Option

Created `AsyncPersonalizationLoader` for loading personalization in the background:

```python
# Start loading in background
await self.personalization_loader.load_in_background(phone_number)

# Check status later
if self.personalization_loader.is_loading(phone_number):
    completed = await self.personalization_loader.wait_for_completion(phone_number, timeout=2.0)
```

## Performance Improvements

### Before
- Initial session creation with personalization: **5-7 seconds**
- Blocking entire event loop during Mem0 calls
- Sequential execution of all operations

### After
- Initial session creation with personalization: **1-2 seconds** (estimated)
- Non-blocking async execution
- Parallel execution of Mem0 operations
- Option to load personalization in background

## Usage Recommendations

1. **For New Sessions**: Use background loading to avoid blocking the initial response
   ```python
   session = await session_manager.get_session(phone_number)  # Fast
   await personalization_loader.load_in_background(phone_number)  # Non-blocking
   ```

2. **For Critical Personalization Needs**: Use direct loading with timeout
   ```python
   session = await session_manager.get_session_with_personalization(phone_number)
   ```

3. **For Testing**: Use the provided test scripts
   ```bash
   python test_performance_simple.py
   python test_personalization_performance.py
   ```

## Files Modified

1. `/src/memory/mem0_manager.py`
   - Added ThreadPoolExecutor
   - Wrapped all Mem0 API calls with run_in_executor
   - Added context parameter to get_personalization_summary
   - Added cleanup method

2. `/src/services/personalization_service.py`
   - Added timing logs
   - Passed context to avoid duplicate calls

3. `/src/core/session_manager.py`
   - Added load_personalization parameter
   - Added timing logs
   - Added get_or_create_session alias

4. `/src/core/async_personalization.py` (new)
   - Background personalization loader
   - Task management for async loading

## Testing

Run the performance test to verify improvements:

```bash
python test_performance_simple.py
```

Expected output:
```
Session creation took: 1.234 seconds
SUCCESS: Session creation completed within acceptable time!
```

## Future Enhancements

1. **Caching**: Implement Redis caching for frequently accessed memories
2. **Batch Operations**: Group multiple Mem0 operations into batches
3. **Connection Pooling**: Reuse Mem0 connections across requests
4. **Selective Loading**: Load only relevant memories based on context
5. **Pre-warming**: Pre-load personalization for frequent users