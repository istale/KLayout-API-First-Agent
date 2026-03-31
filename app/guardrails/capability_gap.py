"""Capability gap detection and reporting.

When the current tool set cannot fulfill a request, this module
provides standardized gap reporting instead of falling back to
native pya/RBA scripts.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class CapabilityGap:
    """Represents a missing capability in the current tool set."""
    missing_capability: str
    reason: str
    suggested_tool: str
    minimum_schema: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to standard JSON structure."""
        return {
            "ok": False,
            "type": "capability_gap",
            "missing_capability": self.missing_capability,
            "reason": self.reason,
            "suggested_tool": self.suggested_tool,
            "minimum_schema": self.minimum_schema,
        }


# Pre-defined capability gaps for common missing features
CAPABILITY_GAP_REGISTRY: Dict[str, CapabilityGap] = {
    "find_shapes_by_hierarchy_path": CapabilityGap(
        missing_capability="find_shapes_by_hierarchy_path",
        reason="Current live-session API cannot locate shapes by explicit hierarchy path.",
        suggested_tool="klayout_session_find_shapes_by_hierarchy_path",
        minimum_schema={
            "hier_path": "string",
            "shape_type": "optional string",
            "layer": "optional string",
        },
    ),
    "query_by_net": CapabilityGap(
        missing_capability="query_by_net",
        reason="Current API cannot query shapes by net name in live session.",
        suggested_tool="klayout_session_query_by_net",
        minimum_schema={
            "net_name": "string",
            "cell": "optional string",
        },
    ),
    "query_by_property": CapabilityGap(
        missing_capability="query_by_property",
        reason="Current API cannot query shapes by user-defined properties.",
        suggested_tool="klayout_session_query_by_property",
        minimum_schema={
            "property_name": "string",
            "property_value": "optional string",
        },
    ),
    "cross_cell_query": CapabilityGap(
        missing_capability="cross_cell_query",
        reason="Current API cannot perform cross-cell shape queries.",
        suggested_tool="klayout_session_cross_cell_query",
        minimum_schema={
            "source_cell": "string",
            "target_cell": "string",
            "layer": "optional string",
        },
    ),
    "instance_query": CapabilityGap(
        missing_capability="instance_query",
        reason="Current API cannot query instance placements by path.",
        suggested_tool="klayout_session_query_instances",
        minimum_schema={
            "cell_name": "string",
            "recursive": "optional boolean",
        },
    ),
}


def detect_capability_gap(user_request: str, plan_result: Dict[str, Any]) -> Optional[CapabilityGap]:
    """Detect if the current plan requires an unavailable capability.
    
    This is a simplified stub. In production, this would analyze
    the user request and planned tool against the available tool set.
    
    Args:
        user_request: The original user request
        plan_result: The planned action result
        
    Returns:
        CapabilityGap if a gap is detected, None otherwise
    """
    # Check if plan_result indicates a gap
    if plan_result.get("type") == "capability_gap":
        gap_key = plan_result.get("missing_capability", "")
        if gap_key in CAPABILITY_GAP_REGISTRY:
            return CAPABILITY_GAP_REGISTRY[gap_key]
        return CapabilityGap(
            missing_capability=gap_key,
            reason=plan_result.get("reason", "Unknown capability gap"),
            suggested_tool=plan_result.get("suggested_tool", ""),
            minimum_schema=plan_result.get("minimum_schema", {}),
        )
    
    return None


def create_capability_gap_response(gap: CapabilityGap) -> str:
    """Generate a human-readable response for a capability gap."""
    return (
        f"無法完成 live-session 操作，缺少 API 能力：{gap.missing_capability}。"
        f" 原因：{gap.reason}。"
        f" 建議新增工具：{gap.suggested_tool}。"
        f" 最小 schema：{gap.minimum_schema}。"
    )
