
import pytest
from unittest.mock import patch, MagicMock
from core.assembly import prepare_node_variables, build_node_messages

@pytest.fixture
def mock_state():
    state = MagicMock()
    state.cur_canonical_node = "ctx_research"
    state.cur_stage = "crs"
    return state
@patch("core.assembly.get_node_tools")
@patch("core.assembly.get_required_fields")
@patch("core.assembly.get_canonical_template")
@patch("core.assembly.format_agent_state")
@patch("core.assembly.load_few_shot_examples")
def test_prepare_node_variables_executor(mock_load_examples, mock_fmt_state, mock_get_template, mock_get_fields, mock_get_tools, mock_state):
    """Test that prepare_node_variables calls load_few_shot_examples with correct arguments."""
    
    # Setup
    mock_get_template.return_value = {"explanation": "Ex"}
    mock_load_examples.return_value = "Few Shot Content"
    mock_get_tools.return_value = ["tool_a"]
    
    # Mocking behaviors
    with patch("core.assembly.load_subskill") as mock_load_sub:
        with patch("core.assembly.load_behavior_snippet") as mock_behavior:
            mock_behavior.return_value = "Constraint"
            mock_load_sub.return_value = {"subskill_prompt": "Prompt"}
            
            # Run
            variables = prepare_node_variables(
                mock_state, 
                "executor", 
                skill_name="test_skill", 
                justification="Because"
            )
            
            print("\n  --> [DEBUG] Generated Variables:", variables.keys())
            print("  --> [DEBUG] Examples Content:", variables.get("examples"))

            assert variables["examples"] == "Few Shot Content"
            mock_behavior.assert_any_call("parallel_tool_use") 
            mock_load_examples.assert_called_with("executor", mock_state.cur_canonical_node)

@patch("core.assembly.prepare_node_variables")
@patch("core.assembly.get_global_system_context")
@patch("core.assembly.load_split_prompt")
def test_build_node_messages(mock_split, mock_global, mock_prep, mock_state):
    """Test that build_node_messages assembles the final list of messages."""
    
    # Setup
    mock_global.return_value = "System Context"
    mock_split.return_value = ("System Instructions", "Task Content")
    mock_prep.return_value = {}
    
    # Run
    messages = build_node_messages(mock_state, "executor", skill_name="test")
    
    print("\n  --> [DEBUG] built messages count:", len(messages))
    print("  --> [DEBUG] Message 0 (System):", messages[0].content[:30] + "...")
    print("  --> [DEBUG] Message 1 (Human):", messages[1].content[:30] + "...")
    
    # Assert
    assert len(messages) == 2
    assert messages[0].content == "System Context"
    assert "System Instructions" in messages[1].content
    assert "Task Content" in messages[1].content
