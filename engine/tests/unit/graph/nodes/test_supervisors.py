import pytest
from unittest.mock import MagicMock
from graph.nodes.supervisors import crp_supervisor_node, pdmp_supervisor_node, rgp_supervisor_node
from graph.state import MainState, ExpertOutputSchema

class TestSupervisors:

ExpertName = Literal[
    "crp_research", "crp_synthesis", "crp_critique", 
    "pdmp_classifier", "pdmp_nudge", "pdmp_critique", 
    "rgp_generator", "rgp_finalize", "rgp_critique"
]
    def test_crp_supervisor_retry_logic(self):
        """
        Verify CRS supervisor loops once on low threshold, then forces continue on second failure.
        """
        # --- 1. Initial State (First Pass) ---
        state = MainState(input_text="test")
        state.cur_phase = "crp"
        state.cur_expert = "crp_critique"
        state.crp.retry_count = 0
        
        # Mock critique with low score
        state.crp.crp_critique = ExpertOutputSchema(subskill_outputs=[], threshold=0.1) 
        state.crp.crp_synthesis = ExpertOutputSchema(subskill_outputs=[], aggregate_summary="Synthesized Content")

        # Mocks
        config = MagicMock()
        deps = MagicMock()

        # Act 1: Should trigger retry
        new_state = crp_supervisor_node(state, config, deps)
        
        # Assert 1
        assert new_state.crp.retry_count == 1
        assert new_state.cur_expert == "crp_research" # Loop back
        assert new_state.crp.status != "done"
        assert new_state.context is None

        # --- 2. Second Pass (Retry) ---
        # Simulate being back at critique after retry
        new_state.cur_expert = "crp_critique"
        
        # Act 2: Should force continue even with low score
        final_state = crp_supervisor_node(new_state, config, deps)

        # Assert 2
        assert final_state.crp.retry_count == 0 # Should reset
        assert final_state.crp.status == "done"
        assert final_state.cur_expert is None
        assert final_state.context == "Synthesized Content" # Saved!

    def test_pdmp_supervisor_retry_logic(self):
        """
        Verify PDMP supervisor logic.
        """
        state = MainState(input_text="test")
        state.cur_phase = "pdmp"
        state.cur_expert = "pdmp_critique"
        state.pdmp.retry_count = 0 
        
        state.pdmp.psy_critique = ExpertOutputSchema(subskill_outputs=[], threshold=0.1)
        state.pdmp.psy_classifier = ExpertOutputSchema(subskill_outputs=[], aggregate_summary="Profile")
        state.pdmp.psy_nudge = ExpertOutputSchema(subskill_outputs=[], aggregate_summary="Nudge")

        # Mocks
        config = MagicMock()
        deps = MagicMock()

        # Act 1: Retry
        new_state = pdmp_supervisor_node(state, config, deps)
        assert new_state.pdmp.retry_count == 1
        assert new_state.cur_expert == "pdmp_classifier"

        # Act 2: Force Continue
        new_state.cur_expert = "pdmp_critique"
        final_state = pdmp_supervisor_node(new_state, config, deps)

        assert final_state.pdmp.status == "done"
        assert final_state.psy_analysis == "Profile"
        assert final_state.nudge_strategy == "Nudge"

    def test_rgp_supervisor_retry_logic(self):
        """
        Verify RGP supervisor logic.
        """
        state = MainState(input_text="test")
        state.cur_phase = "rgp"
        state.cur_expert = "rgp_critique"
        state.rgp.retry_count = 0
        
        state.rgp.rgp_critique = ExpertOutputSchema(subskill_outputs=[], threshold=0.1)
        state.rgp.rgp_finalized = ExpertOutputSchema(subskill_outputs=[], aggregate_summary="Final Draft")

        # Mocks
        config = MagicMock()
        deps = MagicMock()

        # Act 1: Retry
        new_state = rgp_supervisor_node(state, config, deps)
        assert new_state.rgp.retry_count == 1
        assert new_state.cur_expert == "rgp_generator"

        # Act 2: Force Continue
        new_state.cur_expert = "rgp_critique"
        final_state = rgp_supervisor_node(new_state, config, deps)
        
        assert final_state.rgp.status == "done"
        assert final_state.response == "Final Draft"

    def test_passing_threshold_resets_retry_count(self):
        """
        If threshold is met on first try, verify state.
        """
        state = MainState(input_text="test")
        state.cur_phase = "crp"
        state.cur_expert = "crp_critique"
        state.crp.crp_critique = ExpertOutputSchema(subskill_outputs=[], threshold=0.9) # High score
        state.crp.crp_synthesis = ExpertOutputSchema(subskill_outputs=[], aggregate_summary="Good Content")

        # Mocks
        config = MagicMock()
        deps = MagicMock()

        new_state = crp_supervisor_node(state, config, deps)
        
        assert new_state.crp.status == "done"
        assert new_state.context == "Good Content"
        assert new_state.crp.retry_count == 0
