"""Graph nodes for KLayout API-First Agent.

Each node is a pure function that takes state and returns state updates.
"""

from typing import Dict, Any, Literal
from langgraph.types import interrupt

from app.graph.state import GraphState
from app.guardrails.native_syntax_detector import detect_native_klayout_violation, ViolationResult
from app.guardrails.capability_gap import detect_capability_gap, CapabilityGap, create_capability_gap_response
from app.tools.approval import requires_approval, build_approval_payload
from app.tools.klayout_session_tools import KLayoutSessionTools


# =============================================================================
# Helper
# =============================================================================

def add_trace(state: GraphState, node_name: str, **kwargs) -> Dict[str, Any]:
    """Add an entry to the trace log."""
    import time
    trace_entry = {
        "timestamp": time.time(),
        "node_name": node_name,
        "session_id": state.get("session_id"),
        **kwargs,
    }
    return {"trace": state.get("trace", []) + [trace_entry]}


# =============================================================================
# Node implementations
# =============================================================================

def node_normalize_request(state: GraphState) -> Dict[str, Any]:
    """Normalize the user request by removing noise and standardizing format."""
    req = state.get("user_request", "").strip()
    
    # Simple normalization: strip, lowercase for detection
    normalized = req
    
    return {
        "normalized_request": normalized,
        **add_trace(state, "normalize_request", 
                   action="normalized", original=req[:50]),
    }


def node_classify_task_type(state: GraphState) -> Dict[str, Any]:
    """Classify the task as live_session, script_generation, or unknown."""
    req = state.get("normalized_request", "").lower()
    
    # Markers that indicate live_session task
    live_markers = [
        "目前", "現在", "選到", "我選", "幫我改", "幫我查",
        "current", "selected", "open view", "這個", "那個",
        "幫我看", "幫我", "開啟的", "打開的", "正在",
    ]
    
    # Markers that indicate script_generation task
    script_markers = [
        "寫腳本", "示範", "範例", "macro", "script", "pya",
        "教我", "範例程式", "範例碼", "sample", "example",
        "生成", "產生", "如何用", "怎麼寫",
    ]
    
    task_type: Literal["live_session", "script_generation", "unknown"] = "live_session"
    
    if any(marker in req for marker in script_markers):
        task_type = "script_generation"
    elif any(marker in req for marker in live_markers):
        task_type = "live_session"
    else:
        # Default to live_session for safety (more restrictive)
        task_type = "live_session"
    
    return {
        "task_type": task_type,
        **add_trace(state, "classify_task_type",
                   action="classified", task_type=task_type),
    }


def node_get_context(state: GraphState, tools: KLayoutSessionTools = None) -> Dict[str, Any]:
    """Get the current KLayout live session context."""
    if tools is None:
        tools = KLayoutSessionTools()
    
    context = tools.klayout_session_get_context()
    session_id = context.get("session_id")
    
    return {
        "context_result": context,
        "session_id": session_id,
        **add_trace(state, "get_context",
                   action="context_fetched", session_id=session_id),
    }


def node_decide_selection_needed(state: GraphState) -> Dict[str, Any]:
    """Decide if the task requires reading the current selection first."""
    req = state.get("normalized_request", "")
    
    selection_markers = [
        "選到", "選取", "selected", "selection", 
        "這些 shape", "這些圖形", "現在選的", "目前選",
        "我選的", "被選中的", "已被選取",
    ]
    
    needs_selection = any(marker in req.lower() for marker in selection_markers)
    
    return {
        "requires_selection": needs_selection,
        **add_trace(state, "decide_selection_needed",
                   action="decided", requires_selection=needs_selection),
    }


def node_get_selection(state: GraphState, tools: KLayoutSessionTools = None) -> Dict[str, Any]:
    """Get the current selection from the live session."""
    if tools is None:
        tools = KLayoutSessionTools()
    
    selection = tools.klayout_session_get_selection(include_geometry=True)
    
    return {
        "selection_result": selection,
        **add_trace(state, "get_selection",
                   action="selection_fetched",
                   selection_count=selection.get("selection_count", 0)),
    }


def node_plan_api_action(state: GraphState) -> Dict[str, Any]:
    """Plan the next API action based on request + context + selection.
    
    This is a stub that creates a simple plan based on keywords.
    In production, this would call an LLM to plan.
    """
    req = state.get("normalized_request", "").lower()
    
    # Simple rule-based planning
    plan: Dict[str, Any] = {
        "tool_name": None,
        "tool_args": {},
        "requires_edit": False,
        "requires_approval": False,
        "impact_summary": "",
    }
    
    if "刪" in req or "delete" in req:
        plan = {
            "tool_name": "klayout_session_delete_selection",
            "tool_args": {},
            "requires_edit": True,
            "requires_approval": True,
            "impact_summary": "Delete selected shapes from layout",
        }
    elif "搬" in req or "移" in req or "move" in req:
        plan = {
            "tool_name": "klayout_session_move_selection",
            "tool_args": {"dx": 0, "dy": 0},
            "requires_edit": True,
            "requires_approval": True,
            "impact_summary": "Move selected shapes",
        }
    elif "複製" in req or "copy" in req:
        plan = {
            "tool_name": "klayout_session_copy_selection_to_layer",
            "tool_args": {"target_layer": "1/0"},
            "requires_edit": True,
            "requires_approval": True,
            "impact_summary": "Copy selection to different layer",
        }
    elif "合併" in req or "merge" in req:
        plan = {
            "tool_name": "klayout_session_merge_selection",
            "tool_args": {},
            "requires_edit": True,
            "requires_approval": True,
            "impact_summary": "Merge selected shapes",
        }
    elif "看" in req or "查" in req or "分析" in req or "get" in req:
        plan = {
            "tool_name": "klayout_session_get_selection",
            "tool_args": {"include_geometry": True},
            "requires_edit": False,
            "requires_approval": False,
            "impact_summary": "Read current selection",
        }
    else:
        # Default to getting context
        plan = {
            "tool_name": "klayout_session_get_context",
            "tool_args": {},
            "requires_edit": False,
            "requires_approval": False,
            "impact_summary": "Get session context",
        }
    
    return {
        "plan_result": plan,
        "requires_edit": plan.get("requires_edit", False),
        "requires_approval": plan.get("requires_approval", False),
        **add_trace(state, "plan_api_action",
                   action="planned", tool_name=plan.get("tool_name")),
    }


def node_detect_native_syntax_violation(state: GraphState) -> Dict[str, Any]:
    """Detect if the plan contains forbidden native KLayout syntax."""
    task_type = state.get("task_type")
    
    if task_type != "live_session":
        return {
            "violation_detected": False,
            "violation_patterns": [],
            "violation_count": state.get("violation_count", 0),
            **add_trace(state, "detect_violation",
                       action="skipped", reason="not_live_session"),
        }
    
    # Check plan text for violations
    plan_text = str(state.get("plan_result", {}))
    vr = detect_native_klayout_violation(plan_text)
    
    new_violation_count = state.get("violation_count", 0)
    if vr.violated:
        new_violation_count += 1
    
    return {
        "violation_detected": vr.violated,
        "violation_patterns": vr.patterns,
        "violation_reason": f"Detected {len(vr.patterns)} forbidden pattern(s)" if vr.violated else None,
        "violation_count": new_violation_count,
        **add_trace(state, "detect_violation",
                   action="detected" if vr.violated else "clean",
                   violated=vr.violated, pattern_count=len(vr.patterns)),
    }


def node_check_tool_authority(state: GraphState) -> Dict[str, Any]:
    """Check if the planned tool is in the authorized whitelist."""
    plan = state.get("plan_result", {})
    tool_name = plan.get("tool_name")
    
    # Authorized tools
    authorized = {
        "klayout_session_get_context",
        "klayout_session_get_selection",
        "klayout_session_query_shapes",
        "klayout_session_describe_shape",
        "klayout_session_move_selection",
        "klayout_session_copy_selection_to_layer",
        "klayout_session_merge_selection",
        "klayout_session_delete_selection",
    }
    
    is_authorized = tool_name in authorized if tool_name else False
    
    if not is_authorized and tool_name:
        return {
            "violation_detected": True,
            "violation_reason": f"Tool '{tool_name}' is not in the authorized whitelist",
            "violation_patterns": state.get("violation_patterns", []) + [f"unauthorized_tool:{tool_name}"],
            **add_trace(state, "check_authority",
                       action="unauthorized", tool_name=tool_name),
        }
    
    return {
        "violation_detected": state.get("violation_detected", False),
        **add_trace(state, "check_authority",
                   action="authorized", tool_name=tool_name),
    }


def node_detect_capability_gap(state: GraphState) -> Dict[str, Any]:
    """Detect if the current tool set lacks capability to fulfill the request."""
    plan = state.get("plan_result", {})
    
    gap = detect_capability_gap(state.get("user_request", ""), plan)
    
    if gap:
        return {
            "capability_gap_detected": True,
            "capability_gap": gap.to_dict(),
            **add_trace(state, "detect_capability_gap",
                       action="gap_detected", missing=gap.missing_capability),
        }
    
    return {
        "capability_gap_detected": False,
        **add_trace(state, "detect_capability_gap",
                   action="no_gap"),
    }


def node_interrupt_for_approval(state: GraphState) -> Dict[str, Any]:
    """Request human approval for high-risk operations using LangGraph interrupt."""
    plan = state.get("plan_result", {})
    session_id = state.get("session_id") or "unknown"
    
    payload = build_approval_payload(
        tool_name=plan.get("tool_name", ""),
        tool_args=plan.get("tool_args", {}),
        session_id=session_id,
        impact_summary=plan.get("impact_summary", ""),
        selection_count=state.get("selection_result", {}).get("selection_count", 0),
    )
    
    # Use LangGraph interrupt to pause and wait for human decision
    decision = interrupt(payload)
    
    return {
        "approval_decision": decision,
        **add_trace(state, "interrupt_for_approval",
                   action="interrupted", tool_name=plan.get("tool_name")),
    }


def node_execute_tool(state: GraphState, tools: KLayoutSessionTools = None) -> Dict[str, Any]:
    """Execute the authorized tool with the planned arguments."""
    if tools is None:
        tools = KLayoutSessionTools()
    
    plan = state.get("plan_result", {})
    tool_name = plan.get("tool_name")
    tool_args = plan.get("tool_args", {})
    
    if not tool_name:
        return {
            "tool_result": {"ok": False, "error": "No tool specified"},
            **add_trace(state, "execute_tool", action="no_tool"),
        }
    
    # Get the method from tools
    if not hasattr(tools, tool_name):
        return {
            "tool_result": {"ok": False, "error": f"Tool '{tool_name}' not found"},
            **add_trace(state, "execute_tool", action="tool_not_found", tool_name=tool_name),
        }
    
    fn = getattr(tools, tool_name)
    
    try:
        result = fn(**tool_args)
        return {
            "tool_result": result,
            **add_trace(state, "execute_tool",
                       action="executed", tool_name=tool_name, success=result.get("ok", False)),
        }
    except Exception as e:
        return {
            "tool_result": {"ok": False, "error": str(e)},
            **add_trace(state, "execute_tool",
                       action="error", tool_name=tool_name, error=str(e)),
        }


def node_finalize_response(state: GraphState) -> Dict[str, Any]:
    """Generate the final response for the user."""
    
    # Capability gap case
    if state.get("capability_gap_detected"):
        gap_dict = state.get("capability_gap", {})
        gap = CapabilityGap(
            missing_capability=gap_dict.get("missing_capability", ""),
            reason=gap_dict.get("reason", ""),
            suggested_tool=gap_dict.get("suggested_tool", ""),
            minimum_schema=gap_dict.get("minimum_schema", {}),
        )
        response = create_capability_gap_response(gap)
        return {
            "final_response": response,
            **add_trace(state, "finalize_response",
                       action="capability_gap", gap=gap.missing_capability),
        }
    
    # Violation case
    if state.get("violation_detected"):
        response = (
            f"規劃包含被禁止的原生 KLayout 控制語法（{len(state.get('violation_patterns', []))} 項違規），"
            f"已拒絕執行並需改寫為 API-first 方案。"
        )
        return {
            "final_response": response,
            **add_trace(state, "finalize_response",
                       action="violation_blocked", patterns=state.get("violation_patterns", [])),
        }
    
    # Tool result case
    tool_result = state.get("tool_result")
    if tool_result:
        if tool_result.get("ok"):
            response = f"已完成操作。结果：{tool_result}"
        else:
            response = f"操作失敗：{tool_result.get('error', 'Unknown error')}"
        return {
            "final_response": response,
            **add_trace(state, "finalize_response",
                       action="completed", ok=tool_result.get("ok", False)),
        }
    
    # Default
    return {
        "final_response": "未執行任何操作。",
        **add_trace(state, "finalize_response",
                   action="no_op"),
    }


def node_script_generation_response(state: GraphState) -> Dict[str, Any]:
    """Generate response for script_generation tasks."""
    response = (
        "這是一個腳本生成任務。你可以生成原生 KLayout (pya/RBA) 腳本作為範例，"
        "但請明確標示這是「腳本範例」而非實際操作 live session。"
    )
    return {
        "final_response": response,
        **add_trace(state, "script_generation_response",
                   action="script_generation_mode"),
    }
