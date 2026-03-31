"""Approval system for high-risk operations.

Defines which tools require human approval before execution.
"""

from typing import List, Set

# Tools that require approval (edit operations)
REQUIRE_APPROVAL_TOOLS: Set[str] = {
    "klayout_session_move_selection",
    "klayout_session_copy_selection_to_layer",
    "klayout_session_merge_selection",
    "klayout_session_delete_selection",
    "klayout_session_replace_shapes",
    "klayout_session_bulk_edit",
}

# Tools that are auto-approved (read-only)
AUTO_APPROVED_TOOLS: Set[str] = {
    "klayout_session_get_context",
    "klayout_session_get_selection",
    "klayout_session_query_shapes",
    "klayout_session_describe_shape",
}


def requires_approval(tool_name: str) -> bool:
    """Check if a tool requires approval before execution."""
    return tool_name in REQUIRE_APPROVAL_TOOLS


def is_auto_approved(tool_name: str) -> bool:
    """Check if a tool is auto-approved (no approval needed)."""
    return tool_name in AUTO_APPROVED_TOOLS


def is_read_only_tool(tool_name: str) -> bool:
    """Check if a tool is read-only (doesn't modify layout)."""
    return tool_name in AUTO_APPROVED_TOOLS


def build_approval_payload(
    tool_name: str,
    tool_args: dict,
    session_id: str,
    impact_summary: str,
    selection_count: int = 0,
) -> dict:
    """Build the payload for an approval interrupt request.
    
    Args:
        tool_name: Name of the tool to be executed
        tool_args: Arguments to be passed to the tool
        session_id: Current KLayout session ID
        impact_summary: Human-readable summary of what will change
        selection_count: Number of selected objects that will be affected
        
    Returns:
        dict payload for the interrupt
    """
    is_destructive = tool_name in {
        "klayout_session_delete_selection",
        "klayout_session_merge_selection",
    }
    
    return {
        "type": "approval_request",
        "session_id": session_id,
        "tool_name": tool_name,
        "tool_args": tool_args,
        "impact_summary": impact_summary,
        "selection_count": selection_count,
        "is_destructive": is_destructive,
        "requires_approval": True,
    }


class ApprovalDecision:
    """Represents the outcome of an approval request."""
    
    APPROVED = "approved"
    REJECTED = "rejected"
    EDITED = "edited"
    
    def __init__(
        self,
        decision: str,
        edited_args: dict = None,
        reason: str = None,
    ):
        self.decision = decision
        self.edited_args = edited_args or {}
        self.reason = reason
    
    @classmethod
    def approved(cls, reason: str = None):
        return cls(cls.APPROVED, reason=reason)
    
    @classmethod
    def rejected(cls, reason: str = None):
        return cls(cls.REJECTED, reason=reason)
    
    @classmethod
    def edited(cls, edited_args: dict, reason: str = None):
        return cls(cls.EDITED, edited_args=edited_args, reason=reason)
    
    @property
    def is_approved(self) -> bool:
        return self.decision == self.APPROVED
    
    @property
    def is_rejected(self) -> bool:
        return self.decision == self.REJECTED
    
    @property
    def was_edited(self) -> bool:
        return self.decision == self.EDITED
