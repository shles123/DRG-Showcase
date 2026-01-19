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


def test_extract_state_value_nested_crp():
    """Test extracting field nested in crp substate."""
    crp = MockObject(my_nested_field="Nested Value")
    state = MockObject(crp=crp)

    val = extract_state_value(state, "my_nested_field")
    assert val == "Nested Value"


def test_extract_state_value_nested_pdmp():
    """Test extracting field nested in pdmp substate."""
    pdmp = MockObject(pdmp_classifier_exe="Classifier Output")
    state = MockObject(pdmp=pdmp)

    val = extract_state_value(state, "pdmp_classifier_exe")
    assert val == "Classifier Output"


def test_extract_state_value_nested_rgp():
    """Test extracting field nested in rgp substate."""
    rgp = MockObject(rgp_drafts_exe="Draft Output")
    state = MockObject(rgp=rgp)

    val = extract_state_value(state, "rgp_drafts_exe")
    assert val == "Draft Output"


def test_extract_state_value_prefers_direct_over_nested():
    """Test that direct attribute takes precedence over nested."""
    crp = MockObject(my_field="Nested Value")
    state = MockObject(my_field="Direct Value", crp=crp)

    val = extract_state_value(state, "my_field")
    assert val == "Direct Value"


def test_extract_state_value_missing():
    """Test graceful failure message."""
    state = MockObject()
    val = extract_state_value(state, "ghost_field")
    assert "Currently no available data" in val


def test_extract_state_value_agg_field_extracts_summary():
    """Test that _agg suffix fields extract summary from aggregator output."""
    agg_output = MockObject(summary="Aggregated summary text")
    state = MockObject(crp_research_agg=agg_output)

    val = extract_state_value(state, "crp_research_agg")
    assert val == "Aggregated summary text"


def test_extract_state_value_with_none_value():
    """Test extraction when field exists but is None."""
    state = MockObject(my_field=None)

    val = extract_state_value(state, "my_field")
    assert val == "No data available"


# --- _extract_clean_content TESTS ---

def test_extract_clean_content_none_input():
    """Test handling of None input."""
    val = _extract_clean_content(None)
    assert val == "No data available"


def test_extract_clean_content_summary_attribute():
    """Test extracting .summary from aggregator output."""
    node_output = MockObject(summary="Final Summary")

    val = _extract_clean_content(node_output)
    assert val == "Final Summary"


def test_extract_clean_content_agg_suffix_with_summary():
    """Test that _agg field_name triggers summary extraction."""
    node_output = MockObject(summary="Agg Summary")

    val = _extract_clean_content(node_output, field_name="crp_research_agg")
    assert val == "Agg Summary"


def test_extract_clean_content_summary_is_none():
    """Test error message when aggregation failed (summary is None)."""
    node_output = MockObject(summary=None)

    val = _extract_clean_content(node_output)
    assert "[ERROR: summary is None - aggregation may have failed]" in val


def test_extract_clean_content_selected_draft():
    """Test extracting .selected_draft for RGP finalizer output."""
    finalizer_output = MockObject(selected_draft="The selected draft content")

    val = _extract_clean_content(finalizer_output)
    assert val == "The selected draft content"


def test_extract_clean_content_content_attribute():
    """Test extracting .content attribute."""
    content_obj = MockObject(content="Content value here")

    val = _extract_clean_content(content_obj)
    assert val == "Content value here"


def test_extract_clean_content_string_primitive():
    """Test handling of string primitive."""
    val = _extract_clean_content("Plain string")
    assert val == "Plain string"


def test_extract_clean_content_int_primitive():
    """Test handling of int primitive."""
    val = _extract_clean_content(42)
    assert val == 42


def test_extract_clean_content_float_primitive():
    """Test handling of float primitive."""
    val = _extract_clean_content(3.14)
    assert val == 3.14


def test_extract_clean_content_bool_primitive():
    """Test handling of bool primitive."""
    val = _extract_clean_content(True)
    assert val is True


def test_extract_clean_content_subskill_outputs():
    """Test extracting from ExecutorOutput with subskill_outputs."""
    executor_output = MockObject(subskill_outputs=[
        {"skill_name": "skill1", "result": "data1"},
        {"skill_name": "skill2", "result": "data2"},
        {"skill_name": "skill3", "result": "data3"},
    ])

    val = _extract_clean_content(executor_output)
    assert "[ExecutorOutput: 3 subskill outputs]" in val


def test_extract_clean_content_subskill_outputs_empty():
    """Test ExecutorOutput with empty subskill_outputs list."""
    executor_output = MockObject(subskill_outputs=[])

    val = _extract_clean_content(executor_output)
    assert "[ExecutorOutput: 0 subskill outputs]" in val


def test_extract_clean_content_fallback_to_str():
    """Test fallback to str() for unknown object types."""
    class CustomObject:
        def __str__(self):
            return "CustomObject string representation"

    obj = CustomObject()
    val = _extract_clean_content(obj)
    assert val == "CustomObject string representation"


def test_extract_clean_content_priority_summary_over_content():
    """Test that summary takes priority over content when both exist."""
    # Object with both summary and content
    obj = MockObject(summary="Summary text", content="Content text")

    val = _extract_clean_content(obj)
    assert val == "Summary text"


def test_extract_clean_content_selected_draft_priority():
    """Test selected_draft is checked before content."""
    # Object with both selected_draft and content (but no summary)
    obj = MockObject(selected_draft="Selected draft", content="Content text")

    val = _extract_clean_content(obj)
    assert val == "Selected draft"
