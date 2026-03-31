"""GraphState definition for KLayout API-First Agent."""

from typing import Literal, Optional, List, Dict, Any
from typing_extensions import TypedDict

TaskType = Literal["live_session", "script_generation", "unknown"]


class GraphState(TypedDict, total=False):
    """Shared state for the LangGraph workflow.
    
    All fields are optional (total=False) to allow partial updates
    during graph execution.
    """
    
    # Request context
    user_request: str
    normalized_request: str
    
    # Task classification
    task_type: TaskType
    session_id: Optional[str]
    
    # Violation tracking
    violation_detected: bool
    violation_reason: Optional[str]
    violation_patterns: List[str]
    violation_count: int
    
    # Decision flags
    requires_selection: bool
    requires_edit: bool
    requires_approval: bool
    
    # Execution results
    context_result: Optional[Dict[str, Any]]
    selection_result: Optional[Dict[str, Any]]
    plan_result: Optional[Dict[str, Any]]
    tool_result: Optional[Dict[str, Any]]
    
    # Capability gap
    capability_gap_detected: bool
    capability_gap: Optional[Dict[str, Any]]
    
    # Final output
    final_response: Optional[str]
    trace: List[Dict[str, Any]]


def create_initial_state(user_request: str) -> GraphState:
    """Factory function to create initial state with defaults."""
    return GraphState(
        user_request=user_request,
        normalized_request="",
        task_type="unknown",
        session_id=None,
        violation_detected=False,
        violation_reason=None,
        violation_patterns=[],
        violation_count=0,
        requires_selection=False,
        requires_edit=False,
        requires_approval=False,
        context_result=None,
        selection_result=None,
        plan_result=None,
        tool_result=None,
        capability_gap_detected=False,
        capability_gap=None,
        final_response=None,
        trace=[],
    )
