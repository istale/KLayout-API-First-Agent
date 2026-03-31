"""Edge routing logic for the KLayout API-First Agent graph."""

from typing import Literal

from app.graph.state import GraphState


# =============================================================================
# Routing functions - these determine which node to go to next
# =============================================================================

def route_after_classify(state: GraphState) -> Literal["get_context", "finalize_response"]:
    """Route after task classification.
    
    - script_generation -> finalize_response (script generation mode)
    - live_session/unknown -> get_context
    """
    task_type = state.get("task_type")
    
    if task_type == "script_generation":
        return "finalize_response"
    
    # Default to live_session workflow
    return "get_context"


def route_selection(state: GraphState) -> Literal["get_selection", "plan_api_action"]:
    """Route after deciding if selection is needed.
    
    - requires_selection=True -> get_selection
    - requires_selection=False -> plan_api_action
    """
    if state.get("requires_selection"):
        return "get_selection"
    return "plan_api_action"


def route_after_violation(state: GraphState) -> Literal["finalize_response", "check_tool_authority"]:
    """Route after violation detection.
    
    - violation_detected -> finalize_response (reject)
    - no violation -> check_tool_authority
    """
    if state.get("violation_detected"):
        return "finalize_response"
    return "check_tool_authority"


def route_after_authority(state: GraphState) -> Literal["finalize_response", "detect_capability_gap"]:
    """Route after tool authority check.
    
    - If still violation -> finalize_response
    - If authorized -> detect_capability_gap
    """
    if state.get("violation_detected"):
        return "finalize_response"
    return "detect_capability_gap"


def route_after_gap(state: GraphState) -> Literal["finalize_response", "interrupt_for_approval", "execute_tool"]:
    """Route after capability gap detection.
    
    - gap_detected -> finalize_response (report gap)
    - no gap, requires_approval=True -> interrupt_for_approval
    - no gap, no approval needed -> execute_tool
    """
    if state.get("capability_gap_detected"):
        return "finalize_response"
    
    if state.get("requires_approval"):
        return "interrupt_for_approval"
    
    return "execute_tool"


def route_after_approval(state: GraphState) -> Literal["execute_tool", "finalize_response"]:
    """Route after approval interrupt.
    
    - approved/edited -> execute_tool
    - rejected -> finalize_response
    """
    decision = state.get("approval_decision", {})
    decision_type = decision.get("decision", "rejected") if isinstance(decision, dict) else decision
    
    if decision_type in ("approved", "edited"):
        return "execute_tool"
    return "finalize_response"


def route_finalize(state: GraphState) -> Literal["script_generation_response", "finalize_response"]:
    """Route in finalize node based on task type.
    
    - script_generation -> script_generation_response
    - others -> finalize_response
    """
    if state.get("task_type") == "script_generation":
        return "script_generation_response"
    return "finalize_response"
