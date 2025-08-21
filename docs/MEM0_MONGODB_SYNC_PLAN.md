# Mem0 to MongoDB Data Synchronization Plan

## Overview
This document outlines the plan to synchronize data stored in Mem0 memory system with MongoDB customer records, ensuring all conversational insights are persisted in structured database format.

## Objective
Create an automated synchronization system that:
- Extracts structured data from Mem0 memories
- Maps extracted facts to MongoDB schema fields
- Maintains data consistency between systems
- Enables both real-time and batch synchronization

## Architecture Components

### 1. Memory-to-MongoDB Sync Service
**File**: `/src/services/mem0_mongodb_sync.py`

**Responsibilities**:
- Parse Mem0 memories and extract structured data
- Map extracted facts to MongoDB Customer schema fields
- Handle data transformation and validation
- Support both real-time and batch synchronization
- Handle conflicts and data merging

**Key Functions**:
```python
async def sync_customer_data(phone_number: str, sync_mode: str = "real-time")
async def batch_sync_all_customers()
async def parse_and_map_memories(memories: List[Dict])
async def merge_with_existing_data(phone_number: str, new_data: Dict)
```

### 2. Enhanced Customer Schema
**Action**: Replace the basic User schema with comprehensive Customer schema

**Current Schema** (Basic):
```python
class User(Document):
    phone_number: str
    name: Optional[str]
    preferences: Dict[str, Any]
    created_at: datetime
```

**Target Schema** (Enhanced):
```python
class Customer(Document):
    # Basic Information
    phone_number: str
    name: Optional[str]
    email: Optional[EmailStr]
    
    # Contact & Address
    addresses: List[Dict[str, Any]]
    
    # AI-Driven Insights
    ai_persona: Optional[AIPersona]
    personality_traits: Dict[str, float]
    
    # Preferences & Attributes
    style_preferences: Dict[str, Any]
    
    # Behavioral Patterns
    buying_patterns: Dict[str, Any]
    
    # Segmentation
    segments: List[str]
    
    # Memory Integration
    mem0_user_id: Optional[str]
    total_memories: int
    memory_summary: Dict[str, Any]
```

### 3. Memory Parser Utility
**File**: `/src/core/memory_parser.py`

**Functions**:
- Extract customer name and email from memories
- Parse product preferences (colors, sizes, brands)
- Identify shopping behaviors and patterns
- Extract communication preferences
- Parse address information
- Determine budget ranges and price sensitivity

**Example Parsing Logic**:
```python
def parse_preferences(memory_text: str) -> Dict:
    if "prefers" in memory_text and "color" in memory_text:
        # Extract color preference
    if "size" in memory_text:
        # Extract size information
    if "budget" in memory_text:
        # Extract budget range
```

### 4. Sync Triggers Implementation

#### Real-time Sync
- Trigger after each WhatsApp message processing
- Update customer profile immediately
- Minimal performance impact

#### Batch Sync
- Run every 30 minutes
- Process all customers with new memories
- Handle bulk updates efficiently

#### Manual Sync
- API endpoint for testing
- Force sync for specific customer
- Debugging and maintenance tool

### 5. Mapping Configuration

## Data Mapping Rules

### Personal Information
| Mem0 Fact | MongoDB Field |
|-----------|---------------|
| "Customer name: X" | `customer.name` |
| "Email: X" | `customer.email` |
| "Delivery location: X" | `customer.addresses` |

### Preferences
| Mem0 Fact | MongoDB Field |
|-----------|---------------|
| "Prefers X color" | `customer.style_preferences.favorite_colors` |
| "Wears size X in Y" | `customer.style_preferences.size_chart` |
| "Brand preference: X" | `customer.style_preferences.preferred_brands` |
| "Material preference: X" | `customer.style_preferences.preferred_materials` |

### Behavioral Patterns
| Mem0 Fact | MongoDB Field |
|-----------|---------------|
| "Budget preference: X" | `customer.buying_patterns.budget_range` |
| "Shopping frequency: X" | `customer.buying_patterns.purchase_frequency` |
| "Preferred shopping time: X" | `customer.buying_patterns.preferred_time` |
| "Decision style: X" | `customer.buying_patterns.decision_speed` |

### Segmentation
| Mem0 Fact | MongoDB Field |
|-----------|---------------|
| "Customer type: repeat buyer" | `customer.segments.append("repeat_buyer")` |
| "Shopping behavior: price conscious" | `customer.segments.append("price_conscious")` |
| "Style segment: fast fashion buyer" | `customer.segments.append("fast_fashion")` |

### Communication
| Mem0 Fact | MongoDB Field |
|-----------|---------------|
| "Communication preference: X" | `customer.communication_preferences.channel` |
| "Preferred contact hours: X" | `customer.communication_preferences.quiet_hours` |
| "Do not disturb: X" | `customer.communication_preferences.blackout_times` |

## Implementation Steps

### Phase 1: Schema Migration
1. Create new Customer model in `/src/models/customer.py`
2. Update database initialization to include Customer model
3. Create migration script for existing User data

### Phase 2: Parser Development
1. Implement memory parser with regex and NLP
2. Create comprehensive test suite
3. Handle edge cases and variations

### Phase 3: Sync Service
1. Build core synchronization logic
2. Implement conflict resolution
3. Add error handling and logging

### Phase 4: Integration
1. Add sync middleware to WhatsApp webhook
2. Set up batch sync cron job
3. Create monitoring dashboard

### Phase 5: Testing & Optimization
1. Test with real customer data
2. Optimize for performance
3. Add metrics and monitoring

## Example Sync Flow

```python
# When a WhatsApp message is received
async def process_whatsapp_message(phone_number: str, message: str):
    # 1. Process with Mem0
    await mem0_client.add_memory(message, user_id=phone_number)
    
    # 2. Trigger sync
    await sync_customer_data(phone_number, sync_mode="real-time")
    
    # 3. Update last_active
    await update_customer_activity(phone_number)
```

## Data Flow Diagram

```
WhatsApp Message
    ↓
Mem0 Processing
    ↓
Memory Storage (Qdrant)
    ↓
Sync Service Triggered
    ↓
Memory Parser
    ↓
Data Mapping
    ↓
MongoDB Update
    ↓
Customer Profile Updated
```

## Benefits

1. **Unified Customer View**: All conversational insights stored in structured format
2. **Real-time Updates**: Customer profiles always current
3. **Rich Segmentation**: Enable advanced customer segmentation
4. **Performance**: Structured queries faster than vector search
5. **Analytics Ready**: Data ready for business intelligence

## Technical Considerations

### Performance
- Use bulk operations for batch sync
- Implement caching for frequent reads
- Async processing to avoid blocking

### Data Consistency
- Handle race conditions
- Implement optimistic locking
- Maintain audit trail

### Error Handling
- Graceful degradation if Mem0 unavailable
- Retry logic for failed syncs
- Alert on sync failures

### Monitoring
- Track sync latency
- Monitor data quality
- Alert on mapping failures

## Future Enhancements

1. **Bi-directional Sync**: MongoDB changes reflected in Mem0
2. **Smart Deduplication**: Prevent duplicate facts
3. **ML-based Mapping**: Use AI to improve mapping accuracy
4. **Real-time Analytics**: Stream processing for insights
5. **Multi-channel Support**: Extend beyond WhatsApp

## Conclusion

This synchronization system ensures that all valuable customer insights captured through conversations are permanently stored in a structured, queryable format. This enables advanced personalization, segmentation, and analytics while maintaining the flexibility of the Mem0 memory system.