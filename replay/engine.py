import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger("ReplayEngine")
logger.setLevel(logging.INFO)

class ReplayEngine:
    """
    Reconstructs an agent's execution chronologically from ClickHouse traces.
    """
    def __init__(self, clickhouse_url: str = "http://localhost:8123"):
        self.clickhouse_url = clickhouse_url

    def fetch_trace(self, trace_id: str) -> List[Dict[str, Any]]:
        # In a real system, this connects to ClickHouse
        # return requests.get(f"{self.clickhouse_url}/?query=SELECT * FROM traces WHERE trace_id='{trace_id}'").json()
        logger.info(f"Fetching trace {trace_id} from ClickHouse...")
        
        # Mocking the trace for demonstration
        return [
            {
                "timestamp": 1700000000.1,
                "event_type": "thought",
                "data": {"thought": "I need to look up the user's billing data."}
            },
            {
                "timestamp": 1700000001.5,
                "event_type": "tool_call",
                "data": {
                    "tool_name": "fetch_billing",
                    "arguments": {"user_id": 123},
                    "result": "{'status': 'success', 'balance': 50}",
                    "latency_ms": 1400
                }
            },
            {
                "timestamp": 1700000002.3,
                "event_type": "tool_call",
                "data": {
                    "tool_name": "charge_account",
                    "arguments": {"user_id": 123, "amount": 100},
                    "result": "error: insufficient funds",
                    "latency_ms": 800
                }
            }
        ]

    def replay(self, trace_id: str):
        events = self.fetch_trace(trace_id)
        events.sort(key=lambda x: x["timestamp"])
        
        logger.info(f"=== 🔄 REPLAYING TRACE {trace_id} ===")
        for i, event in enumerate(events):
            event_type = event["event_type"]
            data = event["data"]
            logger.info(f"Frame {i+1} [{event_type.upper()}]:")
            if event_type == "thought":
                logger.info(f"  💭 Thought: {data.get('thought')}")
            elif event_type == "tool_call":
                logger.info(f"  🛠️ Tool: {data.get('tool_name')}")
                logger.info(f"     Args: {data.get('arguments')}")
                logger.info(f"     Result: {data.get('result')}")
                logger.info(f"     Latency: {data.get('latency_ms')}ms")
        logger.info("====================================")

if __name__ == "__main__":
    engine = ReplayEngine()
    engine.replay("demo-trace-1234")
