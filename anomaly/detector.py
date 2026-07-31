import time
import json
import logging
from typing import Dict, Any, List

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("AnomalyDetector")

class AnomalyDetector:
    """
    Simulates real-time anomaly detection by evaluating trace events
    against baselines.
    """
    def __init__(self):
        # In a real system, this would be loaded from a model or DB
        self.baselines = {
            "avg_latency_ms": 1500,
            "max_tool_failures_per_trace": 2,
            "max_context_tokens": 8000
        }
        self.active_traces = {}

    def process_event(self, event: Dict[str, Any]):
        trace_id = event.get("trace_id")
        event_type = event.get("event_type")
        data = event.get("data", {})
        
        if trace_id not in self.active_traces:
            self.active_traces[trace_id] = {
                "events": [],
                "tool_failures": 0,
                "total_latency": 0
            }
            
        trace_ctx = self.active_traces[trace_id]
        trace_ctx["events"].append(event)
        
        # Check for anomalies
        if event_type == "tool_call":
            latency = data.get("latency_ms", 0)
            result = str(data.get("result", ""))
            
            if "error" in result.lower():
                trace_ctx["tool_failures"] += 1
                
            if latency > self.baselines["avg_latency_ms"] * 3:
                logger.warning(f"🚨 ANOMALY [Trace {trace_id}]: Latency spike detected ({latency}ms).")
                
            if trace_ctx["tool_failures"] > self.baselines["max_tool_failures_per_trace"]:
                logger.error(f"🚨 CRITICAL ANOMALY [Trace {trace_id}]: Too many tool failures. Root cause likely hallucinated tool args.")
                self.trigger_alert(trace_id, "Excessive Tool Failures")

    def trigger_alert(self, trace_id: str, reason: str):
        # Integrates with Slack/PagerDuty
        logger.info(f"🔔 ALERT TRIGGERED for Trace {trace_id} -> Reason: {reason}")
        # Build the replay link
        replay_link = f"http://localhost:3000/replay/{trace_id}"
        logger.info(f"🔗 Replay Link: {replay_link}")

if __name__ == "__main__":
    logger.info("Starting Anomaly Detector service...")
    detector = AnomalyDetector()
    # Dummy loop simulating reading from ClickHouse/Kafka
    while True:
        time.sleep(10)
        pass
