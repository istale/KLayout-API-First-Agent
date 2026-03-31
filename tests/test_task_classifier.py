"""Tests for task type classification."""

import pytest
from app.graph.state import create_initial_state, GraphState
from app.graph.nodes import node_normalize_request, node_classify_task_type


class TestTaskClassifier:
    """Test cases for task type classification."""
    
    def test_live_session_markers(self):
        """Test that live session markers are correctly classified."""
        live_session_phrases = [
            "幫我看目前選到的 polygon",
            "幫我看現在打開的 cell",
            "把這些 shape 搬到 M2",
            "分析我現在選到的 shape",
            "幫我找目前畫面裡某個 layer 的 shape",
            "我選到的 polygon",
            "目前選到的",
            "現在的 view",
            "current selection",
            "selected shapes",
        ]
        
        for phrase in live_session_phrases:
            state = create_initial_state(phrase)
            state = node_normalize_request(state)
            state = node_classify_task_type(state)
            assert state["task_type"] == "live_session", f"Failed for: {phrase}"
    
    def test_script_generation_markers(self):
        """Test that script generation markers are correctly classified."""
        script_phrases = [
            "幫我寫一段 pya 範例",
            "示範如何用 RecursiveShapeIterator",
            "教我怎麼 enumerate shapes",
            "寫個 macro 給我",
            "generate a pya script",
            "給我一個 script 範例",
            "pya 範例程式",
            "sample code for KLayout",
            "example of using pya",
        ]
        
        for phrase in script_phrases:
            state = create_initial_state(phrase)
            state = node_normalize_request(state)
            state = node_classify_task_type(state)
            assert state["task_type"] == "script_generation", f"Failed for: {phrase}"
    
    def test_default_to_live_session(self):
        """Test that unknown requests default to live_session for safety."""
        unknown_phrases = [
            "hello",
            "test",
            "what can you do",
            "???",
        ]
        
        for phrase in unknown_phrases:
            state = create_initial_state(phrase)
            state = node_normalize_request(state)
            state = node_classify_task_type(state)
            assert state["task_type"] == "live_session", f"Failed for: {phrase}"
    
    def test_normalize_request(self):
        """Test request normalization."""
        test_cases = [
            ("  幫我看目前選到的 polygon  ", "幫我看目前選到的 polygon"),
            ("  Hello  ", "Hello"),
        ]
        
        for input_req, expected in test_cases:
            state = create_initial_state(input_req)
            state = node_normalize_request(state)
            assert state["normalized_request"] == expected
    
    def test_trace_updated_on_classify(self):
        """Test that trace is updated when classifying task type."""
        state = create_initial_state("幫我看目前選到的")
        state = node_normalize_request(state)
        state = node_classify_task_type(state)
        
        assert len(state["trace"]) >= 2
        trace_node_names = [t.get("node_name") for t in state["trace"]]
        assert "normalize_request" in trace_node_names
        assert "classify_task_type" in trace_node_names
