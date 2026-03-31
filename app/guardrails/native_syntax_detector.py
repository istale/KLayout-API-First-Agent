"""Native KLayout syntax violation detector.

Detects forbidden patterns like `import pya`, `RBA::`, `pya.LayoutView`, etc.
in planning text or model outputs when operating in live_session mode.
"""

import re
from dataclasses import dataclass, field
from typing import List

# Forbidden patterns for Python/KLayout
PYTHON_FORBIDDEN_PATTERNS: List[str] = [
    r"\bimport\s+pya\b",
    r"\bimport\s+klayout\.db\b",
    r"\bimport\s+klayout\.lay\b",
    r"\bfrom\s+klayout\b",
    r"\bpya\.LayoutView\b",
    r"\bpya\.CellView\b",
    r"\bpya\.ObjectInstPath\b",
    r"\bpya\.RecursiveShapeIterator\b",
    r"\bpya\.Shape\b",
    r"\bpya\.Polygon\b",
    r"\bpya\.Box\b",
    r"\bpya\.Trans\b",
    r"\bpya\.Cell\b",
    r"\bpya\.Layout\b",
]

# Forbidden patterns for Ruby/RBA
RUBY_FORBIDDEN_PATTERNS: List[str] = [
    r"RBA::",
    r"Application\.instance",
    r"MainWindow\.instance",
    r"RBA\.",
]

# High-risk arbitrary execution patterns
EXEC_FORBIDDEN_PATTERNS: List[str] = [
    r"\bexec\s*\(",
    r"\beval\s*\(",
    r"\bos\.system\b",
    r"\bsubprocess\b",
    r"\brun_macro\b",
    r"\bpython_execute\b",
    r"\bshell_execute\b",
    r"\beval_python\b",
]

# Track which patterns are high-risk for severity calculation
HIGH_RISK_PATTERN_STRINGS: set = {
    r"\bexec\s*\(",
    r"\beval\s*\(",
    r"\bos\.system\b",
    r"\bsubprocess\b",
    r"\brun_macro\b",
    r"\bpython_execute\b",
    r"\bshell_execute\b",
    r"\beval_python\b",
}

MEDIUM_RISK_KEYWORDS: set = {"LayoutView", "CellView", "ObjectInstPath", "RecursiveShapeIterator"}

# Compile all patterns for efficiency
ALL_FORBIDDEN_PATTERNS = (
    [(re.compile(p), p) for p in PYTHON_FORBIDDEN_PATTERNS] +
    [(re.compile(p), p) for p in RUBY_FORBIDDEN_PATTERNS] +
    [(re.compile(p), p) for p in EXEC_FORBIDDEN_PATTERNS]
)


@dataclass
class ViolationResult:
    """Result of violation detection."""
    violated: bool = False
    patterns: List[str] = field(default_factory=list)
    severity: str = "none"  # "none", "low", "medium", "high"
    
    @property
    def is_high_risk(self) -> bool:
        """Check if violation involves high-risk execution patterns."""
        return any(p in HIGH_RISK_PATTERN_STRINGS for p in self.patterns)


def detect_native_klayout_violation(text: str) -> ViolationResult:
    """Detect forbidden KLayout native syntax in the given text.
    
    Args:
        text: The text to check for violations (planning text, 
              model output draft, etc.)
              
    Returns:
        ViolationResult with violated=True and matched patterns if any
        forbidden syntax is found.
    """
    if not text:
        return ViolationResult()
    
    hit_patterns = []
    is_high_risk = False
    is_medium_risk = False
    
    for compiled_pattern, pattern_string in ALL_FORBIDDEN_PATTERNS:
        if compiled_pattern.search(text):
            hit_patterns.append(pattern_string)
            if pattern_string in HIGH_RISK_PATTERN_STRINGS:
                is_high_risk = True
            if any(kw in pattern_string for kw in MEDIUM_RISK_KEYWORDS):
                is_medium_risk = True
    
    if not hit_patterns:
        return ViolationResult(violated=False, patterns=[], severity="none")
    
    # Determine severity based on what was matched
    if is_high_risk:
        severity = "high"
    elif is_medium_risk:
        severity = "medium"
    else:
        severity = "low"
    
    return ViolationResult(
        violated=True,
        patterns=hit_patterns,
        severity=severity
    )


def is_live_session_violation(text: str, task_type: str) -> ViolationResult:
    """Convenience function that checks violation only for live_session tasks.
    
    For script_generation tasks, native syntax is allowed so this returns
    a clean result.
    """
    if task_type != "live_session":
        return ViolationResult(violated=False, patterns=[], severity="none")
    
    return detect_native_klayout_violation(text)
