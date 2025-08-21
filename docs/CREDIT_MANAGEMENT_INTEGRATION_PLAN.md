# Credit Management System Integration Plan

## Overview
Integrate the Customer Connect credit management service into your WhatsApp bot system to track and control API usage across different services.

## Current System Analysis
Your system currently uses:
- **FAL API** (TryOnService) - Virtual try-on functionality
- **OpenAI API** (OpenAIManager) - LLM processing and embeddings
- **Twilio API** - WhatsApp messaging
- **Multiple Services**: Image processing, personalization, MCP tools

## Credit System Architecture
Based on your configuration:
- **CREDIT_CONSUME_KEY**: `Credit_Consume_Key_1d2fb7031d8fb3d1ca1d871789f429864b313b71b291b4bff3851ad6ab52`
- **ALLOWED_SERVICES**: `whatsapp-bot`, `customer-data`
- **Repository**: https://github.com/Customer-Connect-NE/credit-management-service

## Integration Strategy

### Phase 1: Credit Service Client Implementation
1. **Create Credit Management Service Client**
   - `src/services/credit_service.py` - Main credit service client
   - HTTP client for credit management API calls
   - Authentication using CREDIT_CONSUME_KEY
   - Service registration and credit consumption tracking

2. **Service Registration**
   - Register `whatsapp-bot` service on startup
   - Register `customer-data` service for database operations
   - Implement health check and service validation

### Phase 2: Credit Consumption Integration Points
1. **TryOnService Integration**
   - Wrap `process_tryon()` method with credit checks
   - Consume credits before FAL API calls
   - Handle insufficient credit scenarios

2. **OpenAI Integration** 
   - Wrap OpenAI calls in `OpenAIManager`
   - Track LLM usage (tokens/requests)
   - Track embedding generation costs

3. **WhatsApp Message Processing**
   - Credit consumption for outbound messages
   - Track message processing costs
   - Image processing credit tracking

### Phase 3: Credit Monitoring & Controls
1. **Credit Middleware**
   - FastAPI middleware for automatic credit tracking
   - Request/response interceptors
   - Service-level credit monitoring

2. **Credit Dashboard Integration**
   - Real-time credit balance checks
   - Usage analytics and reporting
   - Alert system for low credits

### Phase 4: Error Handling & Fallbacks
1. **Graceful Degradation**
   - Disable expensive features when credits low
   - Fallback to cheaper alternatives
   - User notifications for service limitations

2. **Credit Threshold Management**
   - Warning thresholds (80%, 90%, 95%)
   - Service disable thresholds (98%)
   - Admin notification system

## Implementation Files

### New Files to Create:
1. `src/services/credit_service.py` - Credit management client
2. `src/middleware/credit_middleware.py` - FastAPI middleware
3. `src/core/credit_manager.py` - Central credit management
4. `config/credit_config.py` - Credit system configuration
5. `tests/test_credit_integration.py` - Credit system tests

### Files to Modify:
1. `src/services/tryon_service.py` - Add credit consumption
2. `src/core/openai_manager.py` - Add credit tracking
3. `src/webhook/twilio_webhook.py` - Add message credit tracking
4. `src/mcp/clothing_tryon_server.py` - Add MCP credit tracking
5. `requirements.txt` - Add credit service dependencies

## Credit Consumption Points

### High-Cost Operations:
- **Virtual Try-On**: 10-50 credits per request
- **OpenAI GPT-4 calls**: 5-20 credits per request
- **Image processing**: 2-10 credits per image
- **Embedding generation**: 1-5 credits per request

### Medium-Cost Operations:
- **WhatsApp messages**: 1-2 credits per message
- **Database queries**: 0.1-1 credits per query
- **Session management**: 0.1 credits per operation

### Low-Cost Operations:
- **Redis operations**: 0.01 credits per operation
- **Local image processing**: 0.1 credits per operation
- **Configuration reads**: 0.01 credits per operation

## Configuration Integration

### Environment Variables:
```env
# Credit Management
CREDIT_SERVICE_URL=https://credit-api.customerconnect.site
CREDIT_CONSUME_KEY=Credit_Consume_Key_1d2fb7031d8fb3d1ca1d871789f429864b313b71b291b4bff3851ad6ab52
ALLOWED_SERVICES=whatsapp-bot,customer-data
CREDIT_WARNING_THRESHOLD=80
CREDIT_DISABLE_THRESHOLD=95

# Service Credit Costs
TRYON_CREDIT_COST=25
OPENAI_GPT4_CREDIT_COST=10  
WHATSAPP_MESSAGE_COST=1
IMAGE_PROCESSING_COST=5
```

### Service Registration:
- Register services on startup
- Validate API key and permissions
- Check service allowlist
- Initialize credit tracking

## Detailed Implementation Steps

### Step 1: Credit Service Client (`src/services/credit_service.py`)

```python
import os
import httpx
import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass
import structlog

@dataclass
class CreditResponse:
    success: bool
    credits_remaining: int
    credits_consumed: int
    message: str

class CreditService:
    def __init__(self):
        self.base_url = os.getenv("CREDIT_SERVICE_URL", "https://credit-api.customerconnect.site")
        self.api_key = os.getenv("CREDIT_CONSUME_KEY")
        self.service_name = os.getenv("SERVICE_NAME", "whatsapp-bot")
        
    async def register_service(self) -> bool:
        """Register this service with credit management system"""
        
    async def consume_credits(self, operation: str, cost: int) -> CreditResponse:
        """Consume credits for an operation"""
        
    async def check_balance(self) -> int:
        """Check current credit balance"""
        
    async def can_afford(self, cost: int) -> bool:
        """Check if service can afford operation"""
```

### Step 2: Credit Manager (`src/core/credit_manager.py`)

```python
from src.services.credit_service import CreditService
from typing import Dict, Callable, Any
import asyncio

class CreditManager:
    def __init__(self):
        self.credit_service = CreditService()
        self.operation_costs = {
            "tryon": 25,
            "openai_gpt4": 10,
            "whatsapp_message": 1,
            "image_processing": 5,
            "embedding": 3
        }
    
    async def with_credit_check(self, operation: str, func: Callable, *args, **kwargs):
        """Decorator-like function to wrap operations with credit checks"""
        
    async def get_operation_cost(self, operation: str) -> int:
        """Get credit cost for operation"""
        
    async def is_service_enabled(self) -> bool:
        """Check if service has enough credits to operate"""
```

### Step 3: Integration Points

#### TryOnService Integration:
```python
# In src/services/tryon_service.py
from src.core.credit_manager import CreditManager

class TryOnService:
    def __init__(self):
        # existing code...
        self.credit_manager = CreditManager()
    
    async def process_tryon(self, user_image_url: str, product_image_url: str, 
                           category: str, phone_number: str) -> Dict[str, Any]:
        
        # Check credits before processing
        return await self.credit_manager.with_credit_check(
            "tryon", 
            self._process_tryon_internal,
            user_image_url, product_image_url, category, phone_number
        )
```

#### OpenAI Integration:
```python
# In src/core/openai_manager.py
from src.core.credit_manager import CreditManager

class OpenAIManager:
    def __init__(self):
        # existing code...
        self.credit_manager = CreditManager()
    
    async def get_completion(self, messages: List[Dict], **kwargs):
        return await self.credit_manager.with_credit_check(
            "openai_gpt4",
            self._get_completion_internal,
            messages, **kwargs
        )
```

### Step 4: FastAPI Middleware (`src/middleware/credit_middleware.py`)

```python
from fastapi import Request, Response
from src.core.credit_manager import CreditManager
import time

class CreditMiddleware:
    def __init__(self, app):
        self.app = app
        self.credit_manager = CreditManager()
    
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            # Check if service is enabled before processing request
            if not await self.credit_manager.is_service_enabled():
                # Return service unavailable response
                pass
                
        await self.app(scope, receive, send)
```

### Step 5: Configuration (`config/credit_config.py`)

```python
import os
from typing import Dict

class CreditConfig:
    # Credit Service Configuration
    CREDIT_SERVICE_URL = os.getenv("CREDIT_SERVICE_URL", "https://credit-api.customerconnect.site")
    CREDIT_CONSUME_KEY = os.getenv("CREDIT_CONSUME_KEY")
    ALLOWED_SERVICES = os.getenv("ALLOWED_SERVICES", "whatsapp-bot,customer-data").split(",")
    
    # Threshold Configuration
    WARNING_THRESHOLD = int(os.getenv("CREDIT_WARNING_THRESHOLD", "80"))
    DISABLE_THRESHOLD = int(os.getenv("CREDIT_DISABLE_THRESHOLD", "95"))
    
    # Operation Costs
    OPERATION_COSTS = {
        "tryon": int(os.getenv("TRYON_CREDIT_COST", "25")),
        "openai_gpt4": int(os.getenv("OPENAI_GPT4_CREDIT_COST", "10")),
        "whatsapp_message": int(os.getenv("WHATSAPP_MESSAGE_COST", "1")),
        "image_processing": int(os.getenv("IMAGE_PROCESSING_COST", "5")),
        "embedding": int(os.getenv("EMBEDDING_CREDIT_COST", "3"))
    }
```

## Testing Strategy

### Unit Tests (`tests/test_credit_integration.py`)
- Mock credit service responses
- Test credit consumption flows
- Test error handling scenarios
- Test threshold enforcement

### Integration Tests
- Test with actual credit service (dev environment)
- Test service registration
- Test credit consumption accuracy
- Test failover scenarios

### Load Tests
- Test credit tracking under high load
- Test concurrent credit consumption
- Test credit service performance impact

## Monitoring and Alerting

### Metrics to Track:
- Credit balance over time
- Credit consumption by operation type
- Failed operations due to insufficient credits
- Service availability percentage
- Credit cost per user interaction

### Alerts:
- Credit balance below warning threshold
- Credit balance below disable threshold
- Credit service unavailable
- Unusually high credit consumption
- Service degradation due to credits

## Deployment Considerations

### Environment Setup:
1. Add credit management environment variables
2. Configure credit service endpoint
3. Set appropriate credit costs per environment
4. Configure monitoring and alerting

### Rollout Strategy:
1. **Phase 1**: Deploy credit tracking (read-only mode)
2. **Phase 2**: Enable credit consumption for non-critical operations
3. **Phase 3**: Enable credit enforcement for all operations
4. **Phase 4**: Enable automatic service degradation

### Rollback Plan:
- Feature flags to disable credit enforcement
- Bypass mechanisms for emergency situations
- Fallback to original service behavior
- Manual credit adjustment capabilities

## Maintenance and Operations

### Regular Tasks:
- Monitor credit usage patterns
- Adjust credit costs based on actual API costs
- Review and optimize high-cost operations
- Update credit thresholds based on business needs

### Troubleshooting:
- Credit service connectivity issues
- Incorrect credit consumption tracking
- False positive credit exhaustion
- Performance impact of credit tracking

This plan provides comprehensive credit management integration while maintaining system performance and reliability.