
import pytest
from unittest.mock import MagicMock, patch
from core.formatting import format_agent_state, format_subskill_outputs, format_template_variables, split_formatted_template
from core.constants import PROMPT_SPLIT_DELIMITER

# --- format_agent_state TESTS ---
def test_format_agent_state_simple_string():
    """Test extracting a simple string field."""
    state = MagicMock()
    state.input_text = "Hello World"
    
    result = format_agent_state(state, ["input_text"])
    assert "### ORIGINAL INPUT TEXT ###" in result
    assert "Hello World" in result


def test_format_agent_state_missing_field():
    """Test extracting a missing field using real state_ops."""
    class DummyState:
        pass
    
    state = DummyState()
    
    result = format_agent_state(state, ["non_existent"])
    assert "### NON EXISTENT ###" in result
    # Matches the real output from core.state_ops.extract_state_value
    assert "Currently no available data" in result

# --- format_subskill_outputs TESTS ---
def test_format_subskill_outputs_source_list():
    """Test formatting sources list."""
    outputs = [{
        "skill_name": "research",
        "sources": [{"title": "T1", "url": "U1"}, {"title": "T2", "url": "U2"}]
    }]
    
    result = format_subskill_outputs(outputs)
    assert "--- RESEARCH ---" in result
    assert "Sources:" in result
    assert "- T1 (U1)" in result
    assert "- T2 (U2)" in result

def test_format_subskill_outputs_booleans():
    """Test boolean formatting (concern_flag)."""
    outputs = [{
        "skill_name": "critique",
        "concern_flag": True,
        "critique_analysis": "Bad"
    }]
    
    result = format_subskill_outputs(outputs)
    assert "Concerns Flag: Yes" in result
    assert "Critique Analysis: Bad" in result

# --- format_template_variables TESTS ---
def test_format_template_variables_success():
    template = "Hello {name}"
    variables = {"name": "World"}
    assert format_template_variables(template, variables) == "Hello World"

def test_format_template_variables_missing():
    template = "Hello {name}"
    with pytest.raises(KeyError):
        format_template_variables(template, {})

# --- split_formatted_template TESTS ---
def test_split_formatted_template_success():
    tpl = f"System Part {PROMPT_SPLIT_DELIMITER} Human Part"
    sys, hum = split_formatted_template(tpl)
    assert sys == "System Part"
    assert hum == "Human Part"

def test_split_formatted_template_fallback():
    tpl = "Only One Part"
    sys, hum = split_formatted_template(tpl)
    assert sys == "Only One Part"
    assert hum == "Please proceed." # Fallback default
