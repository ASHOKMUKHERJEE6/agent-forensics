import asyncio
import functools
import inspect
import json
import os
import time
import uuid
import httpx
from typing import Any, Callable, Dict, Optional
import threading

class AgentForensics:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(AgentForensics, cls).__new__(cls)
                cls._instance._init()
            return cls._instance

    def _init(self):
        self.agent_id = os.getenv("AGENT_ID", str(uuid.uuid4()))
        self.agent_version = os.getenv("AGENT_VERSION", "1.0.0")
        self.ingestion_url = os.getenv("AGENT_FORENSICS_INGEST_URL", "http://localhost:8080/ingest")
        self.batch_size = int(os.getenv("AGENT_FORENSICS_BATCH_SIZE", "10"))
        self._buffer = []
        self._buffer_lock = threading.Lock()
        
        # Background flush loop
        self._loop = None
        self._thread = threading.Thread(target=self._start_background_loop, daemon=True)
        self._thread.start()

    def _start_background_loop(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._periodic_flush())

    async def _periodic_flush(self):
        while True:
            await asyncio.sleep(2)
            await self._flush_buffer()

    async def _flush_buffer(self):
        to_flush = []
        with self._buffer_lock:
            if not self._buffer:
                return
            to_flush = self._buffer[:]
            self._buffer.clear()
            
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    self.ingestion_url,
                    json={"agent_id": self.agent_id, "traces": to_flush},
                    timeout=2.0
                )
        except Exception as e:
            # Drop silently in prod to avoid blocking agent
            pass

    def emit(self, event_type: str, data: Dict[str, Any]):
        event = {
            "trace_id": str(uuid.uuid4()),
            "timestamp": time.time(),
            "event_type": event_type,
            "agent_id": self.agent_id,
            "agent_version": self.agent_version,
            "data": data
        }
        with self._buffer_lock:
            self._buffer.append(event)
            if len(self._buffer) >= self.batch_size:
                if self._loop:
                    asyncio.run_coroutine_threadsafe(self._flush_buffer(), self._loop)

    def record_thought(self, thought: str, context: Optional[Dict[str, Any]] = None):
        """Record an agent's reasoning/decision point"""
        self.emit("thought", {"thought": thought, "context": context or {}})

    def record_tool_call(self, tool_name: str, arguments: Dict[str, Any], result: Any, latency_ms: float):
        """Record a specific tool execution"""
        self.emit("tool_call", {
            "tool_name": tool_name,
            "arguments": arguments,
            "result": str(result), # stringify to avoid JSON serialization errors
            "latency_ms": latency_ms
        })

    def record_state(self, variables: Dict[str, Any]):
        """Record state changes like context window size, memory updates"""
        self.emit("state_change", {"state": variables})

_forensics = AgentForensics()

def record_thought(thought: str, context: Optional[Dict[str, Any]] = None):
    _forensics.record_thought(thought, context)

def record_tool_call(tool_name: str, arguments: Dict[str, Any], result: Any, latency_ms: float):
    _forensics.record_tool_call(tool_name, arguments, result, latency_ms)

def record_state(variables: Dict[str, Any]):
    _forensics.record_state(variables)

def trace(func: Callable) -> Callable:
    """
    Decorator to automatically trace function execution, capturing arguments, 
    return values, and latency.
    """
    if inspect.iscoroutinefunction(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                latency = (time.time() - start_time) * 1000
                _forensics.record_tool_call(func.__name__, {"args": args, "kwargs": kwargs}, result, latency)
                return result
            except Exception as e:
                latency = (time.time() - start_time) * 1000
                _forensics.record_tool_call(func.__name__, {"args": args, "kwargs": kwargs}, {"error": str(e)}, latency)
                raise
        return async_wrapper
    else:
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                latency = (time.time() - start_time) * 1000
                _forensics.record_tool_call(func.__name__, {"args": args, "kwargs": kwargs}, result, latency)
                return result
            except Exception as e:
                latency = (time.time() - start_time) * 1000
                _forensics.record_tool_call(func.__name__, {"args": args, "kwargs": kwargs}, {"error": str(e)}, latency)
                raise
        return sync_wrapper

__all__ = ["trace", "record_thought", "record_tool_call", "record_state"]
