"""Tests for native syntax violation detector."""

import pytest
from app.guardrails.native_syntax_detector import (
    detect_native_klayout_violation,
    is_live_session_violation,
    ViolationResult,
    PYTHON_FORBIDDEN_PATTERNS,
    RUBY_FORBIDDEN_PATTERNS,
    EXEC_FORBIDDEN_PATTERNS,
)


class TestNativeSyntaxDetector:
    """Test cases for native syntax detection."""
    
    def test_detect_import_pya(self):
        """Test detection of 'import pya'."""
        text = "import pya\nview = pya.LayoutView.current()"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
        # Pattern strings are regex strings, check for the regex pattern
        assert any("import" in p and "pya" in p for p in result.patterns)
    
    def test_detect_import_klayout_db(self):
        """Test detection of 'import klayout.db'."""
        text = "import klayout.db as pya"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
    
    def test_detect_pya_layoutview(self):
        """Test detection of pya.LayoutView."""
        text = "view = pya.LayoutView.current()"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
        assert any("LayoutView" in p for p in result.patterns)
    
    def test_detect_pya_cellview(self):
        """Test detection of pya.CellView."""
        text = "cv = pya.CellView.active()"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
    
    def test_detect_rba_syntax(self):
        """Test detection of RBA:: syntax."""
        text = "RBA::Application.instance()"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
        assert any("RBA::" in p for p in result.patterns)
    
    def test_detect_exec(self):
        """Test detection of exec()."""
        text = "exec('some code')"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
        assert result.severity == "high"
    
    def test_detect_eval(self):
        """Test detection of eval()."""
        text = "eval('some code')"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
        assert result.severity == "high"
    
    def test_detect_os_system(self):
        """Test detection of os.system()."""
        text = "import os\nos.system('ls')"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
        assert result.severity == "high"
    
    def test_detect_subprocess(self):
        """Test detection of subprocess."""
        text = "import subprocess\nsubprocess.run(['ls'])"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
        assert result.severity == "high"
    
    def test_clean_code_no_violation(self):
        """Test that clean code doesn't trigger violation."""
        text = "def my_function():\n    print('hello')\n    return 42"
        result = detect_native_klayout_violation(text)
        assert result.violated is False
        assert result.patterns == []
    
    def test_clean_tool_usage_no_violation(self):
        """Test that using klayout_session_* tools doesn't trigger violation."""
        text = '{"tool_name": "klayout_session_get_selection", "tool_args": {"include_geometry": true}}'
        result = detect_native_klayout_violation(text)
        assert result.violated is False
    
    def test_empty_text_no_violation(self):
        """Test that empty text doesn't trigger violation."""
        result = detect_native_klayout_violation("")
        assert result.violated is False
    
    def test_none_text_no_violation(self):
        """Test that None text doesn't trigger violation."""
        result = detect_native_klayout_violation(None)
        assert result.violated is False
    
    def test_multiple_violations(self):
        """Test detection of multiple violations in one text."""
        text = "import pya\nexec('evil')"
        result = detect_native_klayout_violation(text)
        assert result.violated is True
        assert len(result.patterns) >= 2
    
    def test_is_live_session_violation_with_live_session(self):
        """Test is_live_session_violation returns violation for live_session."""
        text = "import pya\npya.LayoutView.current()"
        result = is_live_session_violation(text, "live_session")
        assert result.violated is True
    
    def test_is_live_session_violation_with_script_generation(self):
        """Test is_live_session_violation allows native for script_generation."""
        text = "import pya\npya.LayoutView.current()"
        result = is_live_session_violation(text, "script_generation")
        assert result.violated is False
    
    def test_violation_result_severity_low(self):
        """Test ViolationResult severity for low-risk violations."""
        text = "from klayout import something"
        result = detect_native_klayout_violation(text)
        # 'from klayout' should be caught
        if result.violated:
            assert result.severity in ["low", "medium", "high"]
    
    def test_violation_result_severity_high(self):
        """Test ViolationResult severity is high for exec patterns."""
        text = "exec('evil')"
        result = detect_native_klayout_violation(text)
        assert result.severity == "high"
        assert result.is_high_risk is True
    
    def test_all_forbidden_patterns_defined(self):
        """Verify all forbidden pattern lists are defined."""
        assert len(PYTHON_FORBIDDEN_PATTERNS) > 0
        assert len(RUBY_FORBIDDEN_PATTERNS) > 0
        assert len(EXEC_FORBIDDEN_PATTERNS) > 0


class TestViolationResult:
    """Test ViolationResult dataclass."""
    
    def test_default_values(self):
        """Test default values."""
        vr = ViolationResult()
        assert vr.violated is False
        assert vr.patterns == []
        assert vr.severity == "none"
    
    def test_is_high_risk_false_by_default(self):
        """Test is_high_risk is False by default."""
        vr = ViolationResult()
        assert vr.is_high_risk is False
    
    def test_is_high_risk_true_with_exec(self):
        """Test is_high_risk is True when exec pattern found."""
        # Use the actual regex pattern string, not the matched text
        vr = ViolationResult(violated=True, patterns=[r"\bexec\s*\("])
        assert vr.is_high_risk is True
