import pytest
from unittest.mock import MagicMock
from core.state_ops import extract_state_value, _extract_clean_content

# --- Nested Object Helpers ---
class MockObject:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

# --- extract_state_value TESTS ---
def test_extract_state_value_direct():
    """Test extracting field directly on state."""
    state = MockObject(my_field="Direct Value")
    val = extract_state_value(state, "my_field")
    assert val == "Direct Value"

def test_extract_state_value_nested():
    """Test extracting field nested in substate (e.g. crs)."""
    # structure: state.crs.my_field
    crs = MockObject(my_nested_field="Nested Value")
    state = MockObject(crs=crs)
    
    val = extract_state_value(state, "my_nested_field")
    assert val == "Nested Value"

def test_extract_state_value_missing():
    """Test graceful failure message."""
    state = MockObject()
    val = extract_state_value(state, "ghost_field")
    assert "Currently no available data" in val

# --- _extract_clean_content TESTS ---
def test_extract_clean_content_canonical_node_basic():
    """Test extracting .aggregate_summary from a complex node output."""
    # Logic mimics a CanonicalNodeOutput object
    summary = MockObject(content="Final Summary")
    node_output = MockObject(aggregate_summary=summary)
    
    val = _extract_clean_content(node_output)
    assert val == "Final Summary"

def test_extract_clean_content_canonical_node_string_summary():
    """Test extracting string aggregate_summary."""
    node_output = MockObject(aggregate_summary="String Summary")
    val = _extract_clean_content(node_output)
    assert val == "String Summary"

def test_extract_clean_content_failure_mode():
    """Test error message when aggregation failed (outputs exist but no summary)."""
    node_output = MockObject(outputs=["raw output"])
    val = _extract_clean_content(node_output)
    assert "[ERROR: CanonicalNodeOutput has outputs but no aggregate_summary" in val
