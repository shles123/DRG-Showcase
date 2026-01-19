"""
Tests for supervisor nodes.
"""
import pytest
from unittest.mock import MagicMock
from graph.nodes.supervisors import (
    crp_supervisor_node,
    pdmp_supervisor_node,
    rgp_supervisor_node,
    global_supervisor_node,
    create_phase_supervisor,
    PhaseSupervisorConfig,
    _crp_on_complete,
    _pdmp_on_complete,
    _rgp_on_complete,
)
from graph.state import MainState
from graph.dependencies import AgentDependencies


@pytest.fixture
def mock_deps():
    """Create mock dependencies for supervisor tests."""
    deps = MagicMock(spec=AgentDependencies)
    deps.telemetry = MagicMock()
    return deps


@pytest.fixture
def crp_state():
    """Create a CRP phase state."""
    state = MainState(input_text="Test input")
    state.cur_phase = "crp"
    state.cur_expert = None
    return state


@pytest.fixture
def pdmp_state():
    """Create a PDMP phase state."""
    state = MainState(input_text="Test input")
    state.cur_phase = "pdmp"
    state.cur_expert = None
    return state


@pytest.fixture
def rgp_state():
    """Create a RGP phase state."""
    state = MainState(input_text="Test input")
    state.cur_phase = "rgp"
    state.cur_expert = None
    return state


class TestCrpSupervisor:
    """Tests for CRP phase supervisor."""

    def test_crp_initial_entry_sets_first_expert(self, crp_state, mock_deps):
        """Test that initial entry sets first expert (researcher)."""
        config = MagicMock()
        result = crp_supervisor_node(crp_state, config, mock_deps)

        assert result.cur_expert == "crp_researcher"
        assert result.crp.status == "in_progress"
        assert result.step_order == 1

    def test_crp_progresses_through_experts(self, crp_state, mock_deps):
        """Test progression through expert sequence."""
        config = MagicMock()

        # Start with researcher
        crp_state.cur_expert = "crp_researcher"
        result = crp_supervisor_node(crp_state, config, mock_deps)
        assert result.cur_expert == "crp_synthesizer"

        # Progress to critiquer
        result.cur_expert = "crp_synthesizer"
        result = crp_supervisor_node(result, config, mock_deps)
        assert result.cur_expert == "crp_critiquer"

    def test_crp_retry_on_low_threshold(self, crp_state, mock_deps):
        """Test retry logic when critique threshold is too low."""
        crp_state.cur_expert = "crp_critiquer"
        crp_state.crp.retry_count = 0

        critique_agg = MagicMock()
        critique_agg.score = 0.3  # Below threshold (0.65)
        crp_state.crp.crp_critique_agg = critique_agg

        synthesis_agg = MagicMock()
        synthesis_agg.summary = "Synthesis"
        crp_state.crp.crp_synthesis_agg = synthesis_agg

        config = MagicMock()
        result = crp_supervisor_node(crp_state, config, mock_deps)

        assert result.crp.retry_count == 1
        assert result.cur_expert == "crp_researcher"  # Loops back
        assert result.crp.status != "done"

    def test_crp_force_continue_after_max_retries(self, crp_state, mock_deps):
        """Test forced continuation after max retries reached."""
        crp_state.cur_expert = "crp_critiquer"
        crp_state.crp.retry_count = 1  # Already retried once

        critique_agg = MagicMock()
        critique_agg.score = 0.3  # Still low
        crp_state.crp.crp_critique_agg = critique_agg

        synthesis_agg = MagicMock()
        synthesis_agg.summary = "Forced synthesis"
        crp_state.crp.crp_synthesis_agg = synthesis_agg

        config = MagicMock()
        result = crp_supervisor_node(crp_state, config, mock_deps)

        assert result.crp.status == "done"
        assert result.crp.retry_count == 0  # Reset
        assert result.cur_expert is None
        assert result.context == "Forced synthesis"

    def test_crp_completes_on_passing_threshold(self, crp_state, mock_deps):
        """Test completion when threshold is met."""
        crp_state.cur_expert = "crp_critiquer"

        critique_agg = MagicMock()
        critique_agg.score = 0.8  # Above threshold
        crp_state.crp.crp_critique_agg = critique_agg

        synthesis_agg = MagicMock()
        synthesis_agg.summary = "Good synthesis"
        crp_state.crp.crp_synthesis_agg = synthesis_agg

        config = MagicMock()
        result = crp_supervisor_node(crp_state, config, mock_deps)

        assert result.crp.status == "done"
        assert result.context == "Good synthesis"
        assert result.cur_expert is None

    def test_crp_handles_none_critique_score(self, crp_state, mock_deps):
        """Test handling when critique score is None."""
        crp_state.cur_expert = "crp_critiquer"
        crp_state.crp.retry_count = 0

        critique_agg = MagicMock()
        critique_agg.score = None  # No score
        crp_state.crp.crp_critique_agg = critique_agg

        synthesis_agg = MagicMock()
        synthesis_agg.summary = "Synthesis"
        crp_state.crp.crp_synthesis_agg = synthesis_agg

        config = MagicMock()
        result = crp_supervisor_node(crp_state, config, mock_deps)

        # Should treat None as 0.0, triggering retry
        assert result.crp.retry_count == 1

    def test_crp_raises_on_unexpected_expert(self, crp_state, mock_deps):
        """Test error on unexpected expert name."""
        crp_state.cur_expert = "invalid_expert"

        config = MagicMock()
        with pytest.raises(ValueError, match="Unexpected CRP step"):
            crp_supervisor_node(crp_state, config, mock_deps)


class TestPdmpSupervisor:
    """Tests for PDMP phase supervisor."""

    def test_pdmp_initial_entry(self, pdmp_state, mock_deps):
        """Test initial entry sets classifier."""
        config = MagicMock()
        result = pdmp_supervisor_node(pdmp_state, config, mock_deps)

        assert result.cur_expert == "pdmp_classifier"
        assert result.pdmp.status == "in_progress"

    def test_pdmp_progresses_through_experts(self, pdmp_state, mock_deps):
        """Test progression: classifier -> nudger -> critiquer."""
        config = MagicMock()

        pdmp_state.cur_expert = "pdmp_classifier"
        result = pdmp_supervisor_node(pdmp_state, config, mock_deps)
        assert result.cur_expert == "pdmp_nudger"

        result.cur_expert = "pdmp_nudger"
        result = pdmp_supervisor_node(result, config, mock_deps)
        assert result.cur_expert == "pdmp_critiquer"

    def test_pdmp_retry_logic(self, pdmp_state, mock_deps):
        """Test PDMP retry on low threshold."""
        pdmp_state.cur_expert = "pdmp_critiquer"
        pdmp_state.pdmp.retry_count = 0

        critique_agg = MagicMock()
        critique_agg.score = 0.2
        pdmp_state.pdmp.pdmp_critique_agg = critique_agg

        classifier_agg = MagicMock()
        classifier_agg.summary = "Profile"
        pdmp_state.pdmp.pdmp_classifier_agg = classifier_agg

        nudge_agg = MagicMock()
        nudge_agg.summary = "Nudge"
        pdmp_state.pdmp.pdmp_nudge_agg = nudge_agg

        config = MagicMock()
        result = pdmp_supervisor_node(pdmp_state, config, mock_deps)

        assert result.pdmp.retry_count == 1
        assert result.cur_expert == "pdmp_classifier"

    def test_pdmp_completion_extracts_outputs(self, pdmp_state, mock_deps):
        """Test that completion extracts psy_analysis and nudge_strategy."""
        pdmp_state.cur_expert = "pdmp_critiquer"

        critique_agg = MagicMock()
        critique_agg.score = 0.9
        pdmp_state.pdmp.pdmp_critique_agg = critique_agg

        classifier_agg = MagicMock()
        classifier_agg.summary = "Psychological profile"
        pdmp_state.pdmp.pdmp_classifier_agg = classifier_agg

        nudge_agg = MagicMock()
        nudge_agg.summary = "Nudge strategy"
        pdmp_state.pdmp.pdmp_nudge_agg = nudge_agg

        config = MagicMock()
        result = pdmp_supervisor_node(pdmp_state, config, mock_deps)

        assert result.pdmp.status == "done"
        assert result.psy_analysis == "Psychological profile"
        assert result.nudge_strategy == "Nudge strategy"


class TestRgpSupervisor:
    """Tests for RGP phase supervisor."""

    def test_rgp_initial_entry(self, rgp_state, mock_deps):
        """Test initial entry sets generator."""
        config = MagicMock()
        result = rgp_supervisor_node(rgp_state, config, mock_deps)

        assert result.cur_expert == "rgp_generator"
        assert result.rgp.status == "in_progress"

    def test_rgp_progresses_through_experts(self, rgp_state, mock_deps):
        """Test progression: generator -> finalizer -> critiquer."""
        config = MagicMock()

        rgp_state.cur_expert = "rgp_generator"
        result = rgp_supervisor_node(rgp_state, config, mock_deps)
        assert result.cur_expert == "rgp_finalizer"

        result.cur_expert = "rgp_finalizer"
        result = rgp_supervisor_node(result, config, mock_deps)
        assert result.cur_expert == "rgp_critiquer"

    def test_rgp_completion_uses_selected_draft(self, rgp_state, mock_deps):
        """Test completion prefers selected_draft over summary."""
        rgp_state.cur_expert = "rgp_critiquer"

        critique_agg = MagicMock()
        critique_agg.score = 0.9
        rgp_state.rgp.rgp_critique_agg = critique_agg

        finalized_agg = MagicMock()
        finalized_agg.selected_draft = "Selected draft content"
        finalized_agg.summary = "Summary fallback"
        rgp_state.rgp.rgp_finalized_agg = finalized_agg

        config = MagicMock()
        result = rgp_supervisor_node(rgp_state, config, mock_deps)

        assert result.rgp.status == "done"
        assert result.response == "Selected draft content"

    def test_rgp_completion_falls_back_to_summary(self, rgp_state, mock_deps):
        """Test completion falls back to summary when no selected_draft."""
        rgp_state.cur_expert = "rgp_critiquer"

        critique_agg = MagicMock()
        critique_agg.score = 0.9
        rgp_state.rgp.rgp_critique_agg = critique_agg

        finalized_agg = MagicMock()
        finalized_agg.selected_draft = None
        finalized_agg.summary = "Summary response"
        rgp_state.rgp.rgp_finalized_agg = finalized_agg

        config = MagicMock()
        result = rgp_supervisor_node(rgp_state, config, mock_deps)

        assert result.response == "Summary response"

    def test_rgp_retry_logic(self, rgp_state, mock_deps):
        """Test RGP retry on low threshold."""
        rgp_state.cur_expert = "rgp_critiquer"
        rgp_state.rgp.retry_count = 0

        critique_agg = MagicMock()
        critique_agg.score = 0.1
        rgp_state.rgp.rgp_critique_agg = critique_agg

        finalized_agg = MagicMock()
        finalized_agg.summary = "Draft"
        rgp_state.rgp.rgp_finalized_agg = finalized_agg

        config = MagicMock()
        result = rgp_supervisor_node(rgp_state, config, mock_deps)

        assert result.rgp.retry_count == 1
        assert result.cur_expert == "rgp_generator"


class TestGlobalSupervisor:
    """Tests for global supervisor."""

    def test_global_transitions_crp_to_pdmp(self, mock_deps):
        """Test transition from CRP to PDMP."""
        state = MainState(input_text="Test")
        state.cur_phase = "crp"
        state.crp.status = "done"

        config = MagicMock()
        result = global_supervisor_node(state, config, mock_deps)

        assert result.cur_phase == "pdmp"

    def test_global_transitions_pdmp_to_rgp(self, mock_deps):
        """Test transition from PDMP to RGP."""
        state = MainState(input_text="Test")
        state.cur_phase = "pdmp"
        state.pdmp.status = "done"

        config = MagicMock()
        result = global_supervisor_node(state, config, mock_deps)

        assert result.cur_phase == "rgp"

    def test_global_transitions_rgp_to_done(self, mock_deps):
        """Test transition from RGP to done."""
        state = MainState(input_text="Test")
        state.cur_phase = "rgp"
        state.rgp.status = "done"

        config = MagicMock()
        result = global_supervisor_node(state, config, mock_deps)

        assert result.cur_phase == "done"

    def test_global_no_transition_when_not_done(self, mock_deps):
        """Test no transition when phase is not done."""
        state = MainState(input_text="Test")
        state.cur_phase = "crp"
        state.crp.status = "in_progress"

        config = MagicMock()
        result = global_supervisor_node(state, config, mock_deps)

        assert result.cur_phase == "crp"  # No change

    def test_global_captures_telemetry(self, mock_deps):
        """Test that global supervisor captures telemetry."""
        state = MainState(input_text="Test")
        state.cur_phase = "crp"
        state.crp.status = "done"

        config = MagicMock()
        global_supervisor_node(state, config, mock_deps)

        mock_deps.telemetry.capture.assert_called_once()
        call_kwargs = mock_deps.telemetry.capture.call_args[1]
        assert call_kwargs["node"] == "SUPERVISOR"


class TestPhaseSupervisorConfig:
    """Tests for PhaseSupervisorConfig and factory."""

    def test_create_phase_supervisor_factory(self, mock_deps):
        """Test that factory creates working supervisor."""
        on_complete_called = []

        def mock_on_complete(state):
            on_complete_called.append(True)
            state.context = "Completed"

        config = PhaseSupervisorConfig(
            phase_name="test",
            expert_sequence=["expert_a", "expert_b"],
            critique_agg_attr="test_critique_agg",
            log_description="Test Phase",
            on_complete=mock_on_complete,
        )

        supervisor = create_phase_supervisor(config)

        # Create test state
        state = MagicMock()
        state.cur_expert = None
        state.test = MagicMock()
        state.test.status = "pending"
        state.test.retry_count = 0
        state.step_order = 0

        runnable_config = MagicMock()
        result = supervisor(state, runnable_config, mock_deps)

        assert result.cur_expert == "test_expert_a"

    def test_phase_config_dataclass_fields(self):
        """Test PhaseSupervisorConfig has correct fields."""
        config = PhaseSupervisorConfig(
            phase_name="crp",
            expert_sequence=["researcher", "synthesizer", "critiquer"],
            critique_agg_attr="crp_critique_agg",
            log_description="Content Research Stage",
            on_complete=lambda s: None,
        )

        assert config.phase_name == "crp"
        assert len(config.expert_sequence) == 3
        assert config.critique_agg_attr == "crp_critique_agg"


class TestOnCompleteCallbacks:
    """Tests for phase completion callbacks."""

    def test_crp_on_complete(self):
        """Test CRP on_complete extracts context."""
        state = MainState(input_text="Test")
        synthesis_agg = MagicMock()
        synthesis_agg.summary = "CRP synthesis"
        state.crp.crp_synthesis_agg = synthesis_agg

        _crp_on_complete(state)

        assert state.context == "CRP synthesis"

    def test_crp_on_complete_none_agg(self):
        """Test CRP on_complete handles None aggregator."""
        state = MainState(input_text="Test")
        state.crp.crp_synthesis_agg = None

        _crp_on_complete(state)

        assert state.context is None

    def test_pdmp_on_complete(self):
        """Test PDMP on_complete extracts psy_analysis and nudge_strategy."""
        state = MainState(input_text="Test")

        classifier_agg = MagicMock()
        classifier_agg.summary = "Classification"
        state.pdmp.pdmp_classifier_agg = classifier_agg

        nudge_agg = MagicMock()
        nudge_agg.summary = "Nudge"
        state.pdmp.pdmp_nudge_agg = nudge_agg

        _pdmp_on_complete(state)

        assert state.psy_analysis == "Classification"
        assert state.nudge_strategy == "Nudge"

    def test_rgp_on_complete_with_selected_draft(self):
        """Test RGP on_complete prefers selected_draft."""
        state = MainState(input_text="Test")

        finalized_agg = MagicMock()
        finalized_agg.selected_draft = "Draft"
        finalized_agg.summary = "Summary"
        state.rgp.rgp_finalized_agg = finalized_agg

        _rgp_on_complete(state)

        assert state.response == "Draft"

    def test_rgp_on_complete_fallback_to_summary(self):
        """Test RGP on_complete falls back to summary."""
        state = MainState(input_text="Test")

        finalized_agg = MagicMock()
        finalized_agg.selected_draft = None
        finalized_agg.summary = "Summary fallback"
        state.rgp.rgp_finalized_agg = finalized_agg

        _rgp_on_complete(state)

        assert state.response == "Summary fallback"

    def test_rgp_on_complete_none_agg(self):
        """Test RGP on_complete handles None aggregator."""
        state = MainState(input_text="Test")
        state.rgp.rgp_finalized_agg = None

        _rgp_on_complete(state)

        assert state.response is None


class TestSupervisorTelemetry:
    """Tests for supervisor telemetry capture."""

    def test_phase_supervisor_captures_telemetry(self, crp_state, mock_deps):
        """Test that phase supervisors capture telemetry."""
        config = MagicMock()
        crp_supervisor_node(crp_state, config, mock_deps)

        mock_deps.telemetry.capture.assert_called_once()
        call_kwargs = mock_deps.telemetry.capture.call_args[1]

        assert call_kwargs["node"] == "SUPERVISOR"
        assert "crp_supervisor" in call_kwargs["model_name"]

    def test_supervisor_telemetry_includes_step_order(self, crp_state, mock_deps):
        """Test telemetry includes step_order."""
        config = MagicMock()
        crp_supervisor_node(crp_state, config, mock_deps)

        call_kwargs = mock_deps.telemetry.capture.call_args[1]
        assert "step_order" in call_kwargs


class TestStepOrderIncrement:
    """Tests for step_order increment behavior."""

    def test_initial_entry_increments_step(self, crp_state, mock_deps):
        """Test step_order increments on initial entry."""
        initial = crp_state.step_order
        config = MagicMock()

        result = crp_supervisor_node(crp_state, config, mock_deps)

        assert result.step_order == initial + 1

    def test_progression_increments_step(self, crp_state, mock_deps):
        """Test step_order increments on expert progression."""
        crp_state.cur_expert = "crp_researcher"
        initial = crp_state.step_order
        config = MagicMock()

        result = crp_supervisor_node(crp_state, config, mock_deps)

        assert result.step_order == initial + 1

    def test_critique_evaluation_increments_step(self, crp_state, mock_deps):
        """Test step_order increments on critique evaluation."""
        crp_state.cur_expert = "crp_critiquer"

        critique_agg = MagicMock()
        critique_agg.score = 0.9
        crp_state.crp.crp_critique_agg = critique_agg

        synthesis_agg = MagicMock()
        synthesis_agg.summary = "Summary"
        crp_state.crp.crp_synthesis_agg = synthesis_agg

        initial = crp_state.step_order
        config = MagicMock()

        result = crp_supervisor_node(crp_state, config, mock_deps)

        assert result.step_order == initial + 1
