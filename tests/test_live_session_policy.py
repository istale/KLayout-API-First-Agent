"""Tests for live session policy enforcement."""

import pytest
from app.graph.state import create_initial_state
from app.graph.nodes import (
    node_normalize_request,
    node_classify_task_type,
    node_decide_selection_needed,
    node_detect_native_syntax_violation,
)
from app.tools.approval import requires_approval, is_auto_approved, build_approval_payload
from app.tools.klayout_session_tools import KLayoutSessionTools


class TestApprovalPolicy:
    """Test cases for approval policy."""
    
    def test_delete_requires_approval(self):
        """Test that delete operations require approval."""
        assert requires_approval("klayout_session_delete_selection") is True
    
    def test_move_requires_approval(self):
        """Test that move operations require approval."""
        assert requires_approval("klayout_session_move_selection") is True
    
    def test_merge_requires_approval(self):
        """Test that merge operations require approval."""
        assert requires_approval("klayout_session_merge_selection") is True
    
    def test_copy_to_layer_requires_approval(self):
        """Test that copy to layer requires approval."""
        assert requires_approval("klayout_session_copy_selection_to_layer") is True
    
    def test_get_context_auto_approved(self):
        """Test that get_context is auto-approved."""
        assert is_auto_approved("klayout_session_get_context") is True
    
    def test_get_selection_auto_approved(self):
        """Test that get_selection is auto-approved."""
        assert is_auto_approved("klayout_session_get_selection") is True
    
    def test_query_shapes_auto_approved(self):
        """Test that query_shapes is auto-approved."""
        assert is_auto_approved("klayout_session_query_shapes") is True
    
    def test_describe_shape_auto_approved(self):
        """Test that describe_shape is auto-approved."""
        assert is_auto_approved("klayout_session_describe_shape") is True


class TestApprovalPayload:
    """Test cases for approval payload building."""
    
    def test_build_payload_basic(self):
        """Test basic payload construction."""
        payload = build_approval_payload(
            tool_name="klayout_session_delete_selection",
            tool_args={},
            session_id="test_123",
            impact_summary="Delete 2 shapes",
            selection_count=2,
        )
        
        assert payload["type"] == "approval_request"
        assert payload["session_id"] == "test_123"
        assert payload["tool_name"] == "klayout_session_delete_selection"
        assert payload["selection_count"] == 2
        assert payload["is_destructive"] is True
    
    def test_build_payload_non_destructive(self):
        """Test payload for non-destructive operation."""
        payload = build_approval_payload(
            tool_name="klayout_session_move_selection",
            tool_args={"dx": 100, "dy": 0},
            session_id="test_123",
            impact_summary="Move shapes by (100, 0)",
            selection_count=1,
        )
        
        assert payload["is_destructive"] is False


class TestSelectionNeededDecision:
    """Test cases for selection needed decision."""
    
    def test_delete_selection_needs_selection(self):
        """Test that delete-related requests need selection."""
        state = create_initial_state("幫我刪掉目前選到的 shape")
        state = node_normalize_request(state)
        state = node_decide_selection_needed(state)
        assert state["requires_selection"] is True
    
    def test_get_context_does_not_need_selection(self):
        """Test that context queries don't need selection."""
        state = create_initial_state("查目前 mode")
        state = node_normalize_request(state)
        state = node_decide_selection_needed(state)
        assert state["requires_selection"] is False
    
    def test_query_shapes_might_need_selection(self):
        """Test query shapes doesn't explicitly need selection flag."""
        state = create_initial_state("查目前開的是哪個 cell")
        state = node_normalize_request(state)
        state = node_decide_selection_needed(state)
        assert state["requires_selection"] is False


class TestViolationDetectionPolicy:
    """Test cases for violation detection in live session context."""
    
    def test_violation_in_plan_live_session(self):
        """Test that native syntax in plan triggers violation for live_session."""
        state = create_initial_state("幫我看目前選到的")
        state["task_type"] = "live_session"
        state["plan_result"] = {
            "tool_name": "python_execute",
            "raw_code": "import pya\npya.LayoutView.current()",
        }
        
        state = node_detect_native_syntax_violation(state)
        assert state["violation_detected"] is True
        assert len(state["violation_patterns"]) > 0
    
    def test_no_violation_for_script_generation(self):
        """Test that native syntax is allowed in script_generation tasks."""
        state = create_initial_state("幫我寫個 pya 範例")
        state["task_type"] = "script_generation"
        state["plan_result"] = {
            "tool_name": "generate_script",
            "raw_code": "import pya\npya.LayoutView.current()",
        }
        
        state = node_detect_native_syntax_violation(state)
        # Should not flag as violation even with pya code
        # because script_generation allows native syntax
        assert state["violation_detected"] is False
    
    def test_authorized_tool_no_violation(self):
        """Test that authorized klayout_session_* tools don't trigger violation."""
        state = create_initial_state("幫我看目前選到的")
        state["task_type"] = "live_session"
        state["plan_result"] = {
            "tool_name": "klayout_session_get_selection",
            "tool_args": {"include_geometry": True},
        }
        
        state = node_detect_native_syntax_violation(state)
        assert state["violation_detected"] is False


class TestKLayoutSessionTools:
    """Test cases for KLayoutSessionTools mock implementation."""
    
    def test_get_context_returns_expected_format(self):
        """Test that get_context returns correct structure."""
        tools = KLayoutSessionTools(session_id="test_session")
        result = tools.klayout_session_get_context()
        
        assert result["ok"] is True
        assert result["source_of_truth"] == "klayout_live_session"
        assert result["session_id"] == "test_session"
        assert "title" in result
        assert "mode_name" in result
    
    def test_get_selection_returns_expected_format(self):
        """Test that get_selection returns correct structure."""
        tools = KLayoutSessionTools()
        result = tools.klayout_session_get_selection(include_geometry=True)
        
        assert result["ok"] is True
        assert result["source_of_truth"] == "klayout_live_session"
        assert "selection_count" in result
        assert "items" in result
    
    def test_delete_returns_destructive_flag(self):
        """Test that delete operation returns destructive flag."""
        tools = KLayoutSessionTools()
        result = tools.klayout_session_delete_selection()
        
        assert result["ok"] is True
        assert result["action"] == "delete_selection"
        assert result["destructive"] is True
