
import pytest
from unittest.mock import patch, MagicMock
from core.assembly import (
    _build_human_message,
    _get_procedural_instruction,
    _get_general_context,
    _get_dynamic_context,
    build_node_messages,
)


@pytest.fixture
def mock_state():
    state = MagicMock()
    state.cur_expert = "crp_researcher"
    state.cur_phase = "crp"
    state.input_text = "Test input"
    state.context = None
    state.psy_analysis = None
    state.nudge_strategy = None
    return state


# --- _build_human_message TESTS ---

@patch("core.assembly._get_general_context")
@patch("core.assembly._get_dynamic_context")
def test_build_human_message(mock_context, mock_general, mock_state):
    """Test that _build_human_message assembles the human message correctly."""
    mock_general.return_value = "General Context"
    mock_context.return_value = "Phase Progress"

    content = _build_human_message(mock_state, "planner")

    assert "General Context" in content
    assert "Phase Progress" in content
    mock_general.assert_called_with(mock_state)
    mock_context.assert_called_with(mock_state, "planner")


@patch("core.assembly._get_general_context")
@patch("core.assembly._get_dynamic_context")
def test_build_human_message_empty_general_context(mock_dynamic, mock_general, mock_state):
    """Test that empty general context is handled gracefully."""
    mock_general.return_value = ""
    mock_dynamic.return_value = "Phase Progress"

    content = _build_human_message(mock_state, "planner")

    # Should only contain phase progress when general is empty
    assert "Phase Progress" in content
    assert content.strip() == "Phase Progress"


# --- build_node_messages TESTS ---

@patch("core.assembly._build_human_message")
@patch("core.assembly._get_procedural_instruction")
@patch("core.assembly.get_global_system_context")
def test_build_node_messages(mock_global, mock_instruction, mock_human, mock_state):
    """Test that build_node_messages assembles the final list of messages."""
    mock_global.return_value = "Global System Context"
    mock_instruction.return_value = "Node Instructions"
    mock_human.return_value = "Human Message Content"

    messages = build_node_messages(mock_state, "planner")

    assert len(messages) == 3
    assert messages[0].content == "Global System Context"
    assert messages[1].content == "Node Instructions"
    assert messages[2].content == "Human Message Content"


@patch("core.assembly._build_human_message")
@patch("core.assembly._get_procedural_instruction")
@patch("core.assembly.get_cache_name")
def test_build_node_messages_skips_global_when_cache_active(
    mock_cache, mock_instruction, mock_human, mock_state
):
    """Test that global system message is skipped when cache is active."""
    mock_cache.return_value = "active-cache-id"
    mock_instruction.return_value = "Node Instructions"
    mock_human.return_value = "Human Message Content"

    messages = build_node_messages(mock_state, "planner")

    # Should only have 2 messages when cache is active
    assert len(messages) == 2
    assert messages[0].content == "Node Instructions"
    assert messages[1].content == "Human Message Content"


# --- _get_procedural_instruction TESTS ---

@patch("core.assembly.load_few_shot_examples")
@patch("core.assembly.load_planner_instructions")
@patch("core.assembly.load_all_skills_metadata")
@patch("core.assembly.load_template")
def test_get_procedural_instruction_planner(
    mock_template, mock_skills, mock_planner_inst, mock_few_shot, mock_state
):
    """Test procedural instruction generation for planner node type."""
    mock_template.return_value = "Planner template with {expert} and {available_subskills} and {planner_instructions} and {few_shot_examples} and {min_subskills}-{max_subskills} and {phase}"
    mock_skills.return_value = [
        {"skill_name": "skill1", "when_to_use": "description1"},
        {"skill_name": "skill2", "when_to_use": "description2"},
    ]
    mock_planner_inst.return_value = "Expert planner instructions"
    mock_few_shot.return_value = "Few shot examples"

    result = _get_procedural_instruction(mock_state, "planner")

    assert "crp_researcher" in result
    assert "skill1" in result
    assert "skill2" in result
    assert "Expert planner instructions" in result
    assert "Few shot examples" in result
    mock_skills.assert_called_with("crp_researcher")


@patch("core.assembly.load_few_shot_examples")
@patch("core.assembly.load_aggregator_instructions")
@patch("core.assembly.load_template")
def test_get_procedural_instruction_aggregator(
    mock_template, mock_agg_inst, mock_few_shot, mock_state
):
    """Test procedural instruction generation for aggregator node type."""
    mock_template.return_value = "Aggregator template with {expert} and {aggregator_instructions} and {few_shot_examples} and {phase}"
    mock_agg_inst.return_value = "Aggregator instructions"
    mock_few_shot.return_value = "Aggregator few shots"

    result = _get_procedural_instruction(mock_state, "aggregator")

    assert "crp_researcher" in result
    assert "Aggregator instructions" in result
    assert "Aggregator few shots" in result
    mock_agg_inst.assert_called_with("crp_researcher")


@patch("core.assembly.load_few_shot_examples")
@patch("core.assembly.load_aggregator_instructions")
@patch("core.assembly.load_template")
def test_get_procedural_instruction_aggregator_empty_few_shot(
    mock_template, mock_agg_inst, mock_few_shot, mock_state
):
    """Test aggregator handles empty few-shot examples."""
    mock_template.return_value = "Template with {few_shot_examples} and {expert} and {aggregator_instructions} and {phase}"
    mock_agg_inst.return_value = "Instructions"
    mock_few_shot.return_value = ""  # Empty few-shot

    result = _get_procedural_instruction(mock_state, "aggregator")

    # Should still work with empty string substituted
    assert "Template with " in result


@patch("core.assembly.load_few_shot_examples")
@patch("core.assembly.load_skill")
@patch("core.assembly.load_template")
def test_get_procedural_instruction_executor(
    mock_template, mock_skill, mock_few_shot, mock_state
):
    """Test procedural instruction generation for executor node type."""
    mock_template.return_value = "Executor template with {expert} and {skill_name} and {justification} and {subskill_prompt} and {few_shot_examples}"
    mock_skill.return_value = {"subskill_prompt": "Do the research task"}
    mock_few_shot.return_value = "Executor examples"

    result = _get_procedural_instruction(
        mock_state,
        "executor",
        skill_name="research_skill",
        justification="Need to gather data"
    )

    assert "crp_researcher" in result
    assert "research_skill" in result
    assert "Need to gather data" in result
    assert "Do the research task" in result
    assert "Executor examples" in result
    mock_skill.assert_called_with("crp_researcher", "research_skill")


@patch("core.assembly.load_few_shot_examples")
@patch("core.assembly.load_skill")
@patch("core.assembly.load_template")
def test_get_procedural_instruction_executor_missing_prompt(
    mock_template, mock_skill, mock_few_shot, mock_state
):
    """Test executor uses fallback when skill has no subskill_prompt."""
    mock_template.return_value = "{subskill_prompt}"
    mock_skill.return_value = {}  # No subskill_prompt key
    mock_few_shot.return_value = ""

    result = _get_procedural_instruction(
        mock_state, "executor", skill_name="test_skill"
    )

    assert result == "No prompt content."


def test_get_procedural_instruction_executor_missing_skill_name(mock_state):
    """Test that executor without skill_name raises ValueError."""
    with pytest.raises(ValueError, match="Executor requires 'skill_name' kwarg"):
        _get_procedural_instruction(mock_state, "executor")


def test_get_procedural_instruction_unknown_node_type(mock_state):
    """Test that unknown node_type raises ValueError."""
    with pytest.raises(ValueError, match="Unknown node_type: invalid_type"):
        _get_procedural_instruction(mock_state, "invalid_type")


# --- _get_general_context TESTS ---

def test_get_general_context_all_fields():
    """Test general context with all fields populated."""
    state = MagicMock()
    state.input_text = "User input"
    state.context = "Background context"
    state.psy_analysis = "Psychological analysis"
    state.nudge_strategy = "Nudge strategy"

    result = _get_general_context(state)

    assert "GENERAL CONTEXT" in result
    assert "ORIGINAL INPUT TEXT" in result
    assert "User input" in result
    assert "CONTEXTUAL SYNTHESIS" in result
    assert "Background context" in result
    assert "PSYCHOLOGICAL ANALYSIS" in result
    assert "NUDGE STRATEGY" in result


def test_get_general_context_only_input():
    """Test general context with only input_text populated."""
    state = MagicMock()
    state.input_text = "User input"
    state.context = None
    state.psy_analysis = None
    state.nudge_strategy = None

    result = _get_general_context(state)

    assert "ORIGINAL INPUT TEXT" in result
    assert "User input" in result
    assert "CONTEXTUAL SYNTHESIS" not in result
    assert "PSYCHOLOGICAL ANALYSIS" not in result


def test_get_general_context_empty():
    """Test general context when all fields are empty."""
    state = MagicMock()
    state.input_text = ""
    state.context = None
    state.psy_analysis = None
    state.nudge_strategy = None

    result = _get_general_context(state)

    assert result == ""


def test_get_general_context_missing_attributes():
    """Test general context when state lacks optional attributes."""
    state = MagicMock(spec=[])  # Empty spec = no attributes

    result = _get_general_context(state)

    assert result == ""


# --- _get_dynamic_context TESTS ---

@patch("core.assembly.format_agent_state")
@patch("core.assembly.get_required_fields")
def test_get_dynamic_context_planner(mock_fields, mock_format, mock_state):
    """Test dynamic context for planner node type."""
    mock_fields.return_value = ["field1", "field2"]
    mock_format.return_value = "Formatted state"

    result = _get_dynamic_context(mock_state, "planner")

    assert "PHASE PROGRESS" in result
    assert "Formatted state" in result
    mock_fields.assert_called_with("crp_researcher")
    mock_format.assert_called_with(mock_state, ["field1", "field2"])


@patch("core.assembly.format_subskill_outputs")
def test_get_dynamic_context_aggregator(mock_format, mock_state):
    """Test dynamic context for aggregator node type."""
    mock_format.return_value = "Formatted outputs"
    subskill_outputs = [{"skill_name": "skill1", "result": "data"}]

    result = _get_dynamic_context(
        mock_state, "aggregator", subskill_outputs=subskill_outputs
    )

    assert "SUBSKILL OUTPUTS" in result
    assert "Formatted outputs" in result
    mock_format.assert_called_with(subskill_outputs)


@patch("core.assembly.format_subskill_outputs")
def test_get_dynamic_context_aggregator_empty_outputs(mock_format, mock_state):
    """Test aggregator with empty subskill outputs."""
    mock_format.return_value = ""

    result = _get_dynamic_context(mock_state, "aggregator", subskill_outputs=[])

    assert "SUBSKILL OUTPUTS" in result
    mock_format.assert_called_with([])


@patch("core.assembly.format_agent_state")
@patch("core.assembly.get_required_fields")
def test_get_dynamic_context_executor(mock_fields, mock_format, mock_state):
    """Test dynamic context for executor node type."""
    mock_fields.return_value = ["field1"]
    mock_format.return_value = "Executor state"

    result = _get_dynamic_context(mock_state, "executor")

    assert "PHASE PROGRESS" in result
    assert "Executor state" in result


def test_get_dynamic_context_unknown_node_type(mock_state):
    """Test that unknown node_type raises ValueError."""
    with pytest.raises(ValueError, match="Unknown node_type: unknown"):
        _get_dynamic_context(mock_state, "unknown")
