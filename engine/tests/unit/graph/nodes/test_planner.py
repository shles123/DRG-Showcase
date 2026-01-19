import pytest
from unittest.mock import MagicMock, patch
from graph.nodes.planner import planner_node
from schemas import StrategicPlannerSchema
from graph.dependencies import AgentDependencies
from graph.state import MainState


@pytest.fixture
def mock_deps():
    """Create mock dependencies for planner tests."""
    executor_service = MagicMock()
    telemetry_service = MagicMock()
    return AgentDependencies(executor_service, telemetry_service)


@pytest.fixture
def mock_state():
    """Create a basic mock state for planner tests."""
    state = MagicMock(spec=MainState)
    state.cur_expert = "crp_researcher"
    state.cur_phase = "crp"
    state.step_order = 0
    state.selected_subskills = None
    return state


@pytest.fixture
def real_state():
    """Create a real MainState for integration-like tests."""
    state = MainState(input_text="Test input for planning")
    state.cur_expert = "crp_researcher"
    state.cur_phase = "crp"
    return state


class TestPlannerNodeSuccess:
    """Tests for successful planner execution paths."""

    def test_planner_success_with_two_subskills(self, mock_state, mock_deps):
        """Test planner succeeds when exactly 2 subskills are selected."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": "skill_a", "justification": "Reason A"},
                    {"skill_name": "skill_b", "justification": "Reason B"},
                ]
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {"model": "test-model"})

            mock_config = MagicMock()
            result = planner_node(mock_state, mock_config, deps=mock_deps)

            assert len(result.selected_subskills) == 2
            assert result.selected_subskills[0].skill_name == "skill_a"
            assert result.selected_subskills[1].skill_name == "skill_b"

    def test_planner_success_with_three_subskills(self, mock_state, mock_deps):
        """Test planner succeeds when 3 subskills are selected (max)."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": "skill_a", "justification": "A"},
                    {"skill_name": "skill_b", "justification": "B"},
                    {"skill_name": "skill_c", "justification": "C"},
                ]
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config = MagicMock()
            result = planner_node(mock_state, mock_config, deps=mock_deps)

            assert len(result.selected_subskills) == 3

    def test_planner_truncates_excess_subskills(self, mock_state, mock_deps):
        """Test planner truncates when more than max subskills are returned."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            # LLM returns 5 subskills but max is 3
            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": f"skill_{i}", "justification": f"J{i}"}
                    for i in range(5)
                ]
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config = MagicMock()
            result = planner_node(mock_state, mock_config, deps=mock_deps)

            # Should be truncated to PLANNER_MAX_SUBSKILLS (3)
            assert len(result.selected_subskills) == 3
            assert result.selected_subskills[0].skill_name == "skill_0"
            assert result.selected_subskills[2].skill_name == "skill_2"


class TestPlannerNodeValidation:
    """Tests for planner validation and error handling."""

    def test_planner_raises_when_too_few_subskills(self, mock_state, mock_deps):
        """Test planner raises ValueError if fewer than minimum subskills."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": "only_one", "justification": "Just one"}
                ]
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config = MagicMock()
            with pytest.raises(ValueError, match="Planner must select at least two subskills"):
                planner_node(mock_state, mock_config, deps=mock_deps)

    def test_planner_raises_when_zero_subskills(self, mock_state, mock_deps):
        """Test planner raises ValueError if no subskills are selected."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            mock_parsed = StrategicPlannerSchema(selected_subskills=[])
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config = MagicMock()
            with pytest.raises(ValueError, match="Planner must select at least two subskills"):
                planner_node(mock_state, mock_config, deps=mock_deps)

    def test_planner_propagates_llm_exception(self, mock_state, mock_deps):
        """Test planner propagates LLM exceptions."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            MockManager.return_value.generate_with_schema.side_effect = Exception("LLM API Error")

            mock_config = MagicMock()
            with pytest.raises(Exception, match="LLM API Error"):
                planner_node(mock_state, mock_config, deps=mock_deps)


class TestPlannerNodeStateManagement:
    """Tests for state updates and step ordering."""

    def test_planner_increments_step_order(self, mock_state, mock_deps):
        """Test that planner increments step_order."""
        initial_step = mock_state.step_order

        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": "a", "justification": "a"},
                    {"skill_name": "b", "justification": "b"},
                ]
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config = MagicMock()
            result = planner_node(mock_state, mock_config, deps=mock_deps)

            assert result.step_order == initial_step + 1

    def test_planner_uses_default_deps_when_none_provided(self, mock_state):
        """Test planner creates default deps when none provided."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]), \
             patch("graph.nodes.planner.AgentDependencies") as MockDeps:

            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": "a", "justification": "a"},
                    {"skill_name": "b", "justification": "b"},
                ]
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})
            MockDeps.return_value.telemetry = MagicMock()

            mock_config = MagicMock()
            # Call without deps argument
            planner_node(mock_state, mock_config, deps=None)

            # Should have created default deps
            MockDeps.assert_called_once()


class TestPlannerNodeTelemetry:
    """Tests for telemetry capture."""

    def test_planner_captures_telemetry(self, mock_state, mock_deps):
        """Test that planner captures telemetry on success."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": "a", "justification": "a"},
                    {"skill_name": "b", "justification": "b"},
                ]
            )
            MockManager.return_value.generate_with_schema.return_value = (
                mock_parsed,
                {"model": "gemini-2.5-flash", "usage_metadata": {"total_tokens": 100}, "cached": True}
            )

            mock_config = MagicMock()
            planner_node(mock_state, mock_config, deps=mock_deps)

            mock_deps.telemetry.capture.assert_called_once()
            call_kwargs = mock_deps.telemetry.capture.call_args[1]

            assert call_kwargs["model_name"] == "gemini-2.5-flash"
            assert call_kwargs["node"] == "planner"
            assert call_kwargs["expert"] == "crp_researcher"
            assert call_kwargs["cached"] is True

    def test_planner_telemetry_uses_unknown_model_fallback(self, mock_state, mock_deps):
        """Test telemetry uses 'unknown' when model not in metadata."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": "a", "justification": "a"},
                    {"skill_name": "b", "justification": "b"},
                ]
            )
            # Return empty metadata
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config = MagicMock()
            planner_node(mock_state, mock_config, deps=mock_deps)

            call_kwargs = mock_deps.telemetry.capture.call_args[1]
            assert call_kwargs["model_name"] == "unknown"


class TestPlannerNodeWithRealState:
    """Integration-like tests using real MainState."""

    def test_planner_with_real_state(self, real_state, mock_deps):
        """Test planner works with real MainState object."""
        with patch("graph.nodes.planner.LLMManager") as MockManager, \
             patch("graph.nodes.planner.build_node_messages", return_value=[]):

            mock_parsed = StrategicPlannerSchema(
                selected_subskills=[
                    {"skill_name": "research", "justification": "Need research"},
                    {"skill_name": "synthesis", "justification": "Need synthesis"},
                ]
            )
            MockManager.return_value.generate_with_schema.return_value = (mock_parsed, {})

            mock_config = MagicMock()
            result = planner_node(real_state, mock_config, deps=mock_deps)

            assert isinstance(result, MainState)
            assert len(result.selected_subskills) == 2
            assert result.step_order == 1
