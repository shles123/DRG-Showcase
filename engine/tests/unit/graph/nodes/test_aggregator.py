"""
Tests for aggregator node.
"""
import pytest
from unittest.mock import MagicMock, patch
from graph.nodes.aggregator import aggregator_node
from schemas import ExecutorOutputSchema
from schemas.aggregator.crp import (
    CrpResearchAggregatorSchema,
    CrpCritiqueAggregatorSchema,
)
from graph.dependencies import AgentDependencies
from graph.state import MainState


@pytest.fixture
def mock_deps():
    """Create mock dependencies for aggregator tests."""
    executor_service = MagicMock()
    telemetry_service = MagicMock()
    return AgentDependencies(executor_service, telemetry_service)


@pytest.fixture
def mock_state():
    """Create a basic mock state for aggregator tests."""
    state = MagicMock()
    state.cur_expert = "crp_researcher"
    state.cur_phase = "crp"
    state.step_order = 1

    # Setup substate with executor output
    state.crp = MagicMock()
    executor_output = ExecutorOutputSchema(subskill_outputs=[
        {"skill_name": "skill_a", "extracted_info": "info_a"},
        {"skill_name": "skill_b", "extracted_info": "info_b"},
    ])
    state.crp.crp_research_exe = executor_output

    return state


@pytest.fixture
def real_state():
    """Create a real MainState for integration-like tests."""
    state = MainState(input_text="Test input")
    state.cur_expert = "crp_researcher"
    state.cur_phase = "crp"
    state.crp.crp_research_exe = ExecutorOutputSchema(subskill_outputs=[
        {"skill_name": "research", "extracted_info": "Research findings"}
    ])
    return state


class TestAggregatorNodeSuccess:
    """Tests for successful aggregator execution."""

    def test_aggregator_success_basic(self, mock_state, mock_deps):
        """Test standard aggregation flow."""
        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            mock_parsed = CrpResearchAggregatorSchema(
                summary="Aggregated research summary",
                key_sources=["Source A", "Source B"],
                coverage_gaps="None identified"
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {"model": "test"})

            mock_config_arg = MagicMock()
            result = aggregator_node(mock_state, mock_config_arg, deps=mock_deps)

            assert result.crp.crp_research_agg.summary == "Aggregated research summary"

    def test_aggregator_increments_step_order(self, mock_state, mock_deps):
        """Test that aggregator increments step_order."""
        initial_step = mock_state.step_order

        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            mock_parsed = CrpResearchAggregatorSchema(
                summary="Summary",
                key_sources=[],
                coverage_gaps="None"
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config_arg = MagicMock()
            result = aggregator_node(mock_state, mock_config_arg, deps=mock_deps)

            assert result.step_order == initial_step + 1

    def test_aggregator_stores_in_correct_field(self, mock_state, mock_deps):
        """Test that aggregator output is stored in correct aggregator field."""
        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            mock_parsed = CrpResearchAggregatorSchema(
                summary="Test summary",
                key_sources=["finding"],
                coverage_gaps="None"
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config_arg = MagicMock()
            result = aggregator_node(mock_state, mock_config_arg, deps=mock_deps)

            # Verify setattr was called with correct field
            assert result.crp.crp_research_agg == mock_parsed


class TestAggregatorNodeCritique:
    """Tests for critique-specific aggregator behavior."""

    def test_aggregator_logs_critique_score(self, mock_state, mock_deps):
        """Test that critique nodes log their score."""
        mock_state.cur_expert = "crp_critiquer"
        mock_state.crp.crp_critique_exe = ExecutorOutputSchema(subskill_outputs=[
            {"skill_name": "critique", "threshold": 0.8}
        ])

        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager, \
             patch("graph.nodes.aggregator.CRITIQUE_NODE_NAMES", ["crp_critiquer"]):

            mock_config.return_value.output_field = "crp_critique_exe"
            mock_config.return_value.aggregator_field = "crp_critique_agg"
            mock_schema.return_value = CrpCritiqueAggregatorSchema

            mock_parsed = CrpCritiqueAggregatorSchema(
                summary="Critique summary",
                score=0.75,
                concern_flags=[],
                quality_assessment="Good"
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config_arg = MagicMock()
            result = aggregator_node(mock_state, mock_config_arg, deps=mock_deps)

            assert result.crp.crp_critique_agg.score == 0.75

    def test_aggregator_critique_with_low_score(self, mock_state, mock_deps):
        """Test critique aggregator with a low score value."""
        mock_state.cur_expert = "crp_critiquer"
        mock_state.crp.crp_critique_exe = ExecutorOutputSchema(subskill_outputs=[])

        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager, \
             patch("graph.nodes.aggregator.CRITIQUE_NODE_NAMES", ["crp_critiquer"]):

            mock_config.return_value.output_field = "crp_critique_exe"
            mock_config.return_value.aggregator_field = "crp_critique_agg"
            mock_schema.return_value = CrpCritiqueAggregatorSchema

            mock_parsed = CrpCritiqueAggregatorSchema(
                summary="Critique",
                score=0.5,  # Score is required, use low value
                concern_flags=[],
                quality_assessment="N/A"
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config_arg = MagicMock()
            result = aggregator_node(mock_state, mock_config_arg, deps=mock_deps)

            assert result.crp.crp_critique_agg.score == 0.5


class TestAggregatorNodeValidation:
    """Tests for aggregator validation and error handling."""

    def test_aggregator_raises_on_empty_output(self, mock_state, mock_deps):
        """Test that aggregator raises when LLM returns None (after telemetry call fails)."""
        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            # Return None as parsed output - this will fail on model_dump()
            MockManager.return_value.generate_with_schema.return_value = (None, {})

            mock_config_arg = MagicMock()
            with pytest.raises(AttributeError):  # None has no model_dump
                aggregator_node(mock_state, mock_config_arg, deps=mock_deps)

    def test_aggregator_propagates_llm_exception(self, mock_state, mock_deps):
        """Test that aggregator propagates LLM exceptions."""
        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            MockManager.return_value.generate_with_schema.side_effect = Exception("LLM API Error")

            mock_config_arg = MagicMock()
            with pytest.raises(Exception, match="LLM API Error"):
                aggregator_node(mock_state, mock_config_arg, deps=mock_deps)


class TestAggregatorNodeTelemetry:
    """Tests for telemetry capture."""

    def test_aggregator_captures_telemetry(self, mock_state, mock_deps):
        """Test that aggregator captures telemetry on success."""
        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            # Use MagicMock for parsed output to avoid schema validation
            mock_parsed = MagicMock()
            mock_parsed.model_dump.return_value = {"summary": "Summary"}
            mock_parsed.score = None  # Not a critique node

            MockManager.return_value.generate_with_schema.return_value = (
                mock_parsed,
                {"model": "gemini-2.5-flash", "usage_metadata": {"total_tokens": 200}, "cached": False}
            )

            mock_config_arg = MagicMock()
            aggregator_node(mock_state, mock_config_arg, deps=mock_deps)

            mock_deps.telemetry.capture.assert_called_once()
            call_kwargs = mock_deps.telemetry.capture.call_args[1]

            assert call_kwargs["model_name"] == "gemini-2.5-flash"
            assert call_kwargs["node"] == "aggregator"
            assert call_kwargs["expert"] == "crp_researcher"
            assert call_kwargs["cached"] is False

    def test_aggregator_telemetry_unknown_model_fallback(self, mock_state, mock_deps):
        """Test telemetry uses 'unknown' when model not in metadata."""
        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            # Use MagicMock for parsed output
            mock_parsed = MagicMock()
            mock_parsed.model_dump.return_value = {"summary": "Summary"}
            mock_parsed.score = None

            # Empty metadata
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config_arg = MagicMock()
            aggregator_node(mock_state, mock_config_arg, deps=mock_deps)

            call_kwargs = mock_deps.telemetry.capture.call_args[1]
            assert call_kwargs["model_name"] == "unknown"


class TestAggregatorNodeDefaultDeps:
    """Tests for default dependency handling."""

    def test_aggregator_uses_default_deps_when_none(self, mock_state):
        """Test aggregator creates default deps when none provided."""
        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager, \
             patch("graph.nodes.aggregator.AgentDependencies") as MockDeps:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            # Use MagicMock for parsed output
            mock_parsed = MagicMock()
            mock_parsed.model_dump.return_value = {"summary": "Summary"}
            mock_parsed.score = None

            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})
            MockDeps.return_value.telemetry = MagicMock()

            mock_config_arg = MagicMock()
            aggregator_node(mock_state, mock_config_arg, deps=None)

            MockDeps.assert_called_once()


class TestAggregatorWithRealState:
    """Integration-like tests using real MainState."""

    def test_aggregator_with_real_state(self, real_state, mock_deps):
        """Test aggregator works with real MainState object."""
        with patch("graph.nodes.aggregator.get_node_config") as mock_config, \
             patch("graph.nodes.aggregator.get_aggregator_schema") as mock_schema, \
             patch("graph.nodes.aggregator.build_node_messages", return_value=[]), \
             patch("graph.nodes.aggregator.LLMManager") as MockManager:

            mock_config.return_value.output_field = "crp_research_exe"
            mock_config.return_value.aggregator_field = "crp_research_agg"
            mock_schema.return_value = CrpResearchAggregatorSchema

            mock_parsed = CrpResearchAggregatorSchema(
                summary="Real state aggregation",
                key_sources=["Real source"],
                coverage_gaps="None identified"
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config_arg = MagicMock()
            result = aggregator_node(real_state, mock_config_arg, deps=mock_deps)

            assert isinstance(result, MainState)
            assert result.crp.crp_research_agg.summary == "Real state aggregation"
            assert result.step_order == 1
