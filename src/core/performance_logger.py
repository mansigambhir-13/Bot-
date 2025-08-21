"""
Performance Logger Module
Comprehensive performance tracking for request processing, LLM calls, and tool executions
"""

import time
import json
import asyncio
import hashlib
import os
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timezone
from contextlib import contextmanager, asynccontextmanager
from dataclasses import dataclass, field, asdict
from enum import Enum
import structlog

logger = structlog.get_logger()

# Performance log file configuration
PERFORMANCE_LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs")
PERFORMANCE_LOG_FILE = os.path.join(PERFORMANCE_LOG_DIR, "performance.log")

# Ensure log directory exists
os.makedirs(PERFORMANCE_LOG_DIR, exist_ok=True)


class StageType(Enum):
    """Types of processing stages"""
    WEBHOOK_PROCESSING = "webhook_processing"
    SESSION_OPERATIONS = "session_operations"
    LLM_PROCESSING = "llm_processing"
    TOOL_EXECUTION = "tool_execution"
    RESPONSE_DELIVERY = "response_delivery"


@dataclass
class LLMCall:
    """Track individual LLM API call"""
    call_number: int
    model: str
    start_time: str
    processing_time_seconds: float = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls_requested: List[str] = field(default_factory=list)
    tool_count: int = 0
    error: Optional[str] = None


@dataclass
class ToolExecution:
    """Track individual tool execution"""
    sequence: int
    tool_name: str
    server: str
    start_time: str
    execution_time_seconds: float = 0
    args_size_bytes: int = 0
    result_size_bytes: int = 0
    success: bool = True
    error: Optional[str] = None
    media_url_generated: bool = False


@dataclass
class MediaOperation:
    """Track media download/upload operations"""
    url: str
    operation_type: str  # download, upload
    start_time: str
    time_seconds: float = 0
    size_bytes: int = 0
    success: bool = True
    error: Optional[str] = None


class PerformanceTracker:
    """Track performance metrics for a single request"""
    
    def __init__(self, request_id: str, phone_number: str):
        self.request_id = request_id
        self.phone_number_hash = hashlib.sha256(phone_number.encode()).hexdigest()[:16]
        self.phone_number = phone_number  # Store original for session operations
        self.start_time = time.time()
        self.timestamp = datetime.now(timezone.utc).isoformat()
        
        # Request metadata
        self.message_content_preview = ""
        self.has_media = False
        self.media_count = 0
        
        # Stage timings (all in seconds)
        self.stage_timings: Dict[str, Dict[str, Any]] = {
            "webhook_processing": {
                "start_time": self.timestamp,
                "validation_time_seconds": 0,
                "media_downloads": [],
                "total_time_seconds": 0
            },
            "session_operations": {
                "initial_retrieval_time_seconds": 0,
                "updates": [],
                "total_time_seconds": 0
            },
            "llm_processing": {
                "total_calls": 0,
                "total_time_seconds": 0,
                "calls": []
            },
            "tool_executions": {
                "total_tools": 0,
                "total_time_seconds": 0,
                "executions": []
            },
            "response_delivery": {
                "formatting_time_seconds": 0,
                "messages_sent": 0,
                "whatsapp_sends": [],
                "total_time_seconds": 0
            }
        }
        
        # Tracking objects
        self.llm_calls: List[LLMCall] = []
        self.tool_executions: List[ToolExecution] = []
        self.media_operations: List[MediaOperation] = []
        
        # Resource usage
        self.resource_usage = {
            "mcp_connection": {
                "connection_id": None,
                "was_reused": False,
                "acquisition_time_seconds": 0
            },
            "redis_operations": 0,
            "s3_operations": 0,
            "external_api_calls": {
                "openai": 0,
                "twilio": 0,
                "e2e_storage": 0
            }
        }
        
        # Current stage tracking
        self._stage_start_times: Dict[str, float] = {}
        self._current_llm_call: Optional[LLMCall] = None
        self._current_tool_execution: Optional[ToolExecution] = None
        
    @contextmanager
    def time_stage(self, stage: StageType):
        """Context manager to time a processing stage"""
        stage_name = stage.value
        start = time.time()
        self._stage_start_times[stage_name] = start
        try:
            yield
        finally:
            elapsed_seconds = time.time() - start
            if stage_name in self.stage_timings:
                self.stage_timings[stage_name]["total_time_seconds"] = round(elapsed_seconds, 3)
    
    @asynccontextmanager
    async def async_time_stage(self, stage: StageType):
        """Async context manager to time a processing stage"""
        stage_name = stage.value
        start = time.time()
        self._stage_start_times[stage_name] = start
        try:
            yield
        finally:
            elapsed_seconds = time.time() - start
            if stage_name in self.stage_timings:
                self.stage_timings[stage_name]["total_time_seconds"] = round(elapsed_seconds, 3)
    
    def start_llm_call(self, model: str) -> LLMCall:
        """Start tracking a new LLM call"""
        call_number = len(self.llm_calls) + 1
        llm_call = LLMCall(
            call_number=call_number,
            model=model,
            start_time=datetime.now(timezone.utc).isoformat()
        )
        self._current_llm_call = llm_call
        self.llm_calls.append(llm_call)
        self.resource_usage["external_api_calls"]["openai"] += 1
        return llm_call
    
    def complete_llm_call(self, 
                         prompt_tokens: int, 
                         completion_tokens: int,
                         tool_calls: List[str] = None,
                         error: str = None):
        """Complete tracking of current LLM call"""
        if self._current_llm_call:
            end_time = time.time()
            start_time = datetime.fromisoformat(
                self._current_llm_call.start_time.replace('Z', '+00:00')
            ).timestamp()
            
            processing_time_seconds = end_time - start_time
            self._current_llm_call.processing_time_seconds = round(processing_time_seconds, 3)
            self._current_llm_call.prompt_tokens = prompt_tokens
            self._current_llm_call.completion_tokens = completion_tokens
            self._current_llm_call.tool_calls_requested = tool_calls or []
            self._current_llm_call.tool_count = len(tool_calls) if tool_calls else 0
            self._current_llm_call.error = error
            
            # Update stage timings
            self.stage_timings["llm_processing"]["total_calls"] = len(self.llm_calls)
            self.stage_timings["llm_processing"]["total_time_seconds"] += self._current_llm_call.processing_time_seconds
            self.stage_timings["llm_processing"]["calls"].append(asdict(self._current_llm_call))
            
            self._current_llm_call = None
    
    def start_tool_execution(self, tool_name: str, server: str, args: Dict[str, Any]) -> ToolExecution:
        """Start tracking a tool execution"""
        sequence = len(self.tool_executions) + 1
        tool_exec = ToolExecution(
            sequence=sequence,
            tool_name=tool_name,
            server=server,
            start_time=datetime.now(timezone.utc).isoformat(),
            args_size_bytes=len(json.dumps(args).encode()) if args else 0
        )
        self._current_tool_execution = tool_exec
        self.tool_executions.append(tool_exec)
        return tool_exec
    
    def complete_tool_execution(self,
                               result: Any = None,
                               success: bool = True,
                               error: str = None,
                               media_url_generated: bool = False):
        """Complete tracking of current tool execution"""
        if self._current_tool_execution:
            end_time = time.time()
            start_time = datetime.fromisoformat(
                self._current_tool_execution.start_time.replace('Z', '+00:00')
            ).timestamp()
            
            execution_time_seconds = end_time - start_time
            self._current_tool_execution.execution_time_seconds = round(execution_time_seconds, 3)
            self._current_tool_execution.success = success
            self._current_tool_execution.error = error
            self._current_tool_execution.media_url_generated = media_url_generated
            
            # Calculate result size
            if result:
                try:
                    result_str = json.dumps(result) if isinstance(result, (dict, list)) else str(result)
                    self._current_tool_execution.result_size_bytes = len(result_str.encode())
                except:
                    self._current_tool_execution.result_size_bytes = 0
            
            # Update stage timings
            self.stage_timings["tool_executions"]["total_tools"] = len(self.tool_executions)
            self.stage_timings["tool_executions"]["total_time_seconds"] += self._current_tool_execution.execution_time_seconds
            self.stage_timings["tool_executions"]["executions"].append(asdict(self._current_tool_execution))
            
            self._current_tool_execution = None
    
    def track_media_operation(self, url: str, operation_type: str, size_bytes: int = 0, success: bool = True, error: str = None):
        """Track a media download or upload operation"""
        media_op = MediaOperation(
            url=url[:100] + "..." if len(url) > 100 else url,  # Truncate long URLs
            operation_type=operation_type,
            start_time=datetime.now(timezone.utc).isoformat(),
            size_bytes=size_bytes,
            success=success,
            error=error
        )
        self.media_operations.append(media_op)
        
        if operation_type == "download":
            self.stage_timings["webhook_processing"]["media_downloads"].append(asdict(media_op))
        
        # Track S3 operations
        if operation_type == "upload" and "s3" in url.lower():
            self.resource_usage["s3_operations"] += 1
            self.resource_usage["external_api_calls"]["e2e_storage"] += 1
    
    def track_session_operation(self, operation: str, time_seconds: float):
        """Track a session/Redis operation"""
        self.stage_timings["session_operations"]["updates"].append({
            "operation": operation,
            "time_seconds": round(time_seconds, 3)
        })
        self.stage_timings["session_operations"]["total_time_seconds"] += time_seconds
        self.resource_usage["redis_operations"] += 1
    
    def track_whatsapp_send(self, message_type: str, size_bytes: int, send_time_seconds: float, media_url: str = None):
        """Track WhatsApp message send"""
        send_data = {
            "message_type": message_type,
            "size_bytes": size_bytes,
            "send_time_seconds": round(send_time_seconds, 3)
        }
        if media_url:
            send_data["media_url"] = media_url[:100] + "..." if len(media_url) > 100 else media_url
        
        self.stage_timings["response_delivery"]["whatsapp_sends"].append(send_data)
        self.stage_timings["response_delivery"]["messages_sent"] += 1
        self.stage_timings["response_delivery"]["total_time_seconds"] += send_time_seconds
        self.resource_usage["external_api_calls"]["twilio"] += 1
    
    def set_mcp_connection_info(self, connection_id: str, was_reused: bool, acquisition_time_seconds: float):
        """Set MCP connection information"""
        self.resource_usage["mcp_connection"] = {
            "connection_id": connection_id,
            "was_reused": was_reused,
            "acquisition_time_seconds": round(acquisition_time_seconds, 3)
        }
    
    def set_request_metadata(self, message_content: str, has_media: bool, media_count: int):
        """Set request metadata"""
        self.message_content_preview = message_content[:50] + "..." if len(message_content) > 50 else message_content
        self.has_media = has_media
        self.media_count = media_count
    
    def calculate_cost_estimate(self) -> float:
        """Calculate estimated cost based on token usage"""
        # Rough cost estimates (update based on actual pricing)
        COST_PER_1K_PROMPT_TOKENS = 0.01  # $0.01 per 1K prompt tokens
        COST_PER_1K_COMPLETION_TOKENS = 0.03  # $0.03 per 1K completion tokens
        
        total_prompt_tokens = sum(call.prompt_tokens for call in self.llm_calls)
        total_completion_tokens = sum(call.completion_tokens for call in self.llm_calls)
        
        cost = (total_prompt_tokens / 1000 * COST_PER_1K_PROMPT_TOKENS +
                total_completion_tokens / 1000 * COST_PER_1K_COMPLETION_TOKENS)
        
        return round(cost, 4)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get the complete performance summary"""
        total_time_seconds = round(time.time() - self.start_time, 3)
        
        # Calculate total tokens
        total_prompt_tokens = sum(call.prompt_tokens for call in self.llm_calls)
        total_completion_tokens = sum(call.completion_tokens for call in self.llm_calls)
        total_tokens = total_prompt_tokens + total_completion_tokens
        
        # Calculate breakdown percentages
        stage_times = {
            stage: self.stage_timings[stage].get("total_time_seconds", 0)
            for stage in self.stage_timings
        }
        total_stage_time = sum(stage_times.values()) or 1  # Avoid division by zero
        
        performance_breakdown = {
            f"{stage}_pct": round((time_seconds / total_stage_time) * 100, 1)
            for stage, time_seconds in stage_times.items()
        }
        
        return {
            "request_id": self.request_id,
            "timestamp": self.timestamp,
            "phone_number_hash": self.phone_number_hash,
            "message_content_preview": self.message_content_preview,
            "has_media": self.has_media,
            "media_count": self.media_count,
            
            "performance_summary": {
                "total_processing_time_seconds": total_time_seconds,
                "total_llm_calls": len(self.llm_calls),
                "total_tool_calls": len(self.tool_executions),
                "total_tokens_used": total_tokens,
                "total_cost_estimate_usd": self.calculate_cost_estimate()
            },
            
            "stage_timings": self.stage_timings,
            "performance_breakdown": performance_breakdown,
            "resource_usage": self.resource_usage
        }
    
    def log_performance(self):
        """Log the performance summary"""
        summary = self.get_performance_summary()
        logger.info("Request performance summary",
                   request_id=self.request_id,
                   total_time_seconds=summary["performance_summary"]["total_processing_time_seconds"],
                   llm_calls=summary["performance_summary"]["total_llm_calls"],
                   tool_calls=summary["performance_summary"]["total_tool_calls"],
                   tokens=summary["performance_summary"]["total_tokens_used"])
        
        # Log detailed JSON for analysis
        logger.debug("Detailed performance metrics", 
                    performance_data=json.dumps(summary, indent=2))
        
        # Save to performance log file
        self._save_to_file(summary)
    
    def _save_to_file(self, summary: Dict[str, Any]):
        """Save performance summary to log file"""
        try:
            # Create log entry with timestamp
            log_entry = {
                "logged_at": datetime.now(timezone.utc).isoformat(),
                "performance_data": summary
            }
            
            # Append to log file (one JSON object per line for easy parsing)
            with open(PERFORMANCE_LOG_FILE, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
            
            logger.debug(f"Performance data saved to {PERFORMANCE_LOG_FILE}")
            
        except Exception as e:
            logger.error(f"Failed to save performance log to file: {e}")


# Global registry for active trackers
_active_trackers: Dict[str, PerformanceTracker] = {}


def get_tracker(request_id: str) -> Optional[PerformanceTracker]:
    """Get active performance tracker by request ID"""
    return _active_trackers.get(request_id)


def create_tracker(request_id: str, phone_number: str) -> PerformanceTracker:
    """Create and register a new performance tracker"""
    tracker = PerformanceTracker(request_id, phone_number)
    _active_trackers[request_id] = tracker
    return tracker


def remove_tracker(request_id: str):
    """Remove tracker from active registry"""
    if request_id in _active_trackers:
        del _active_trackers[request_id]


@contextmanager
def track_operation(tracker: PerformanceTracker, operation_name: str):
    """Generic context manager to track any operation timing"""
    start = time.time()
    try:
        yield
    finally:
        elapsed_ms = (time.time() - start) * 1000
        logger.debug(f"{operation_name} completed", 
                    request_id=tracker.request_id,
                    time_ms=round(elapsed_ms, 2))


@asynccontextmanager
async def async_track_operation(tracker: PerformanceTracker, operation_name: str):
    """Async context manager to track any operation timing"""
    start = time.time()
    try:
        yield
    finally:
        elapsed_ms = (time.time() - start) * 1000
        logger.debug(f"{operation_name} completed",
                    request_id=tracker.request_id, 
                    time_ms=round(elapsed_ms, 2))