"""Runtime logging and observability for the KLayout API-First Agent."""

import json
import time
from typing import List, Dict, Any, Optional
from pathlib import Path


class TraceLogger:
    """Logger for graph execution traces.
    
    Provides structured logging for:
    - node execution
    - tool calls
    - violation detection
    - capability gaps
    - approval decisions
    """
    
    def __init__(self, log_dir: Optional[Path] = None):
        self.log_dir = log_dir or Path(".")
        self.current_trace: List[Dict[str, Any]] = []
        self.session_id: Optional[str] = None
    
    def start_session(self, session_id: str):
        """Start a new logging session."""
        self.session_id = session_id
        self.current_trace = []
    
    def log_node(
        self,
        node_name: str,
        task_type: str,
        decision: str,
        tool_name: Optional[str] = None,
        tool_args: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        """Log a node execution."""
        entry = {
            "timestamp": time.time(),
            "type": "node_execution",
            "node_name": node_name,
            "task_type": task_type,
            "decision": decision,
            "session_id": self.session_id,
        }
        if tool_name:
            entry["tool_name"] = tool_name
        if tool_args:
            entry["tool_args"] = tool_args
        entry.update(kwargs)
        
        self.current_trace.append(entry)
    
    def log_violation(
        self,
        node_name: str,
        patterns: List[str],
        severity: str,
        **kwargs,
    ):
        """Log a violation detection."""
        entry = {
            "timestamp": time.time(),
            "type": "violation",
            "node_name": "detect_violation",
            "patterns": patterns,
            "severity": severity,
            "session_id": self.session_id,
        }
        entry.update(kwargs)
        
        self.current_trace.append(entry)
    
    def log_capability_gap(
        self,
        missing_capability: str,
        suggested_tool: str,
        **kwargs,
    ):
        """Log a capability gap detection."""
        entry = {
            "timestamp": time.time(),
            "type": "capability_gap",
            "missing_capability": missing_capability,
            "suggested_tool": suggested_tool,
            "session_id": self.session_id,
        }
        entry.update(kwargs)
        
        self.current_trace.append(entry)
    
    def log_approval(
        self,
        tool_name: str,
        decision: str,
        reason: Optional[str] = None,
    ):
        """Log an approval decision."""
        entry = {
            "timestamp": time.time(),
            "type": "approval",
            "tool_name": tool_name,
            "decision": decision,
            "reason": reason,
            "session_id": self.session_id,
        }
        
        self.current_trace.append(entry)
    
    def log_tool_call(
        self,
        tool_name: str,
        tool_args: Dict[str, Any],
        result: Dict[str, Any],
    ):
        """Log a tool call and its result."""
        entry = {
            "timestamp": time.time(),
            "type": "tool_call",
            "tool_name": tool_name,
            "tool_args": tool_args,
            "result_ok": result.get("ok", False),
            "result_summary": {k: v for k, v in result.items() if k != "ok"},
            "session_id": self.session_id,
        }
        
        self.current_trace.append(entry)
    
    def save_trace(self, filename: Optional[str] = None):
        """Save the current trace to a JSON file."""
        if not self.current_trace:
            return
        
        if filename is None:
            import uuid
            filename = f"trace_{self.session_id or uuid.uuid4().hex[:8]}_{int(time.time())}.json"
        
        filepath = self.log_dir / filename
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "session_id": self.session_id,
                "total_entries": len(self.current_trace),
                "trace": self.current_trace,
            }, f, indent=2, ensure_ascii=False)
        
        return str(filepath)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the current trace."""
        if not self.current_trace:
            return {"total_entries": 0}
        
        return {
            "total_entries": len(self.current_trace),
            "by_type": self._count_by_type(),
            "nodes_executed": list(set(
                e.get("node_name") for e in self.current_trace 
                if e.get("type") == "node_execution"
            )),
            "tools_used": list(set(
                e.get("tool_name") for e in self.current_trace 
                if e.get("type") == "tool_call"
            )),
            "violations": len([e for e in self.current_trace if e.get("type") == "violation"]),
            "capability_gaps": len([e for e in self.current_trace if e.get("type") == "capability_gap"]),
        }
    
    def _count_by_type(self) -> Dict[str, int]:
        """Count entries by type."""
        counts: Dict[str, int] = {}
        for entry in self.current_trace:
            t = entry.get("type", "unknown")
            counts[t] = counts.get(t, 0) + 1
        return counts


# Global trace logger instance
_global_logger: Optional[TraceLogger] = None


def get_logger() -> TraceLogger:
    """Get the global trace logger instance."""
    global _global_logger
    if _global_logger is None:
        _global_logger = TraceLogger()
    return _global_logger


def reset_logger():
    """Reset the global logger."""
    global _global_logger
    _global_logger = None
