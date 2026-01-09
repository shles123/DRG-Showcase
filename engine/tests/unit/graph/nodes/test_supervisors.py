import pytest
from unittest.mock import MagicMock
from graph.nodes.supervisors import crs_supervisor_node, pdms_supervisor_node, rds_supervisor_node
from graph.state import MainState, CanonicalNodeSchema

class TestSupervisors:

    def test_crs_supervisor_retry_logic(self):
        """
        Verify CRS supervisor loops once on low threshold, then forces continue on second failure.
        """
        # --- 1. Initial State (First Pass) ---
        state = MainState(input_text="test")
        state.cur_stage = "crs"
        state.cur_canonical_node = "ctx_critique"
        state.crs.retry_count = 0
        
        # Mock critique with low score
        state.crs.ctx_critique = CanonicalNodeSchema(subskill_outputs=[], threshold=0.1) 
        state.crs.ctx_synthesis = CanonicalNodeSchema(subskill_outputs=[], aggregate_summary="Synthesized Content")

        # Mocks
        config = MagicMock()
        deps = MagicMock()

        # Act 1: Should trigger retry
        new_state = crs_supervisor_node(state, config, deps)
        
        # Assert 1
        assert new_state.crs.retry_count == 1
        assert new_state.cur_canonical_node == "ctx_research" # Loop back
        assert new_state.crs.status != "done"
        assert new_state.context is None

        # --- 2. Second Pass (Retry) ---
        # Simulate being back at critique after retry
        new_state.cur_canonical_node = "ctx_critique"
        
        # Act 2: Should force continue even with low score
        final_state = crs_supervisor_node(new_state, config, deps)

        # Assert 2
        assert final_state.crs.retry_count == 0 # Should reset
        assert final_state.crs.status == "done"
        assert final_state.cur_canonical_node is None
        assert final_state.context == "Synthesized Content" # Saved!

    def test_pdms_supervisor_retry_logic(self):
        """
        Verify PDMS supervisor logic.
        """
        state = MainState(input_text="test")
        state.cur_stage = "pdms"
        state.cur_canonical_node = "psy_critique"
        state.pdms.retry_count = 0 
        
        state.pdms.psy_critique = CanonicalNodeSchema(subskill_outputs=[], threshold=0.1)
        state.pdms.psy_classifier = CanonicalNodeSchema(subskill_outputs=[], aggregate_summary="Profile")
        state.pdms.psy_nudge = CanonicalNodeSchema(subskill_outputs=[], aggregate_summary="Nudge")

        # Mocks
        config = MagicMock()
        deps = MagicMock()

        # Act 1: Retry
        new_state = pdms_supervisor_node(state, config, deps)
        assert new_state.pdms.retry_count == 1
        assert new_state.cur_canonical_node == "psy_classifier"

        # Act 2: Force Continue
        new_state.cur_canonical_node = "psy_critique"
        final_state = pdms_supervisor_node(new_state, config, deps)
        
        assert final_state.pdms.status == "done"
        assert final_state.psy_analysis == "Profile"
        assert final_state.nudge_strategy == "Nudge"

    def test_rds_supervisor_retry_logic(self):
        """
        Verify RDS supervisor logic.
        """
        state = MainState(input_text="test")
        state.cur_stage = "rds"
        state.cur_canonical_node = "draft_critique"
        state.rds.retry_count = 0
        
        state.rds.draft_critique = CanonicalNodeSchema(subskill_outputs=[], threshold=0.1)
        state.rds.draft_finalized = CanonicalNodeSchema(subskill_outputs=[], aggregate_summary="Final Draft")

        # Mocks
        config = MagicMock()
        deps = MagicMock()

        # Act 1: Retry
        new_state = rds_supervisor_node(state, config, deps)
        assert new_state.rds.retry_count == 1
        assert new_state.cur_canonical_node == "draft_generator"

        # Act 2: Force Continue
        new_state.cur_canonical_node = "draft_critique"
        final_state = rds_supervisor_node(new_state, config, deps)
        
        assert final_state.rds.status == "done"
        assert final_state.response == "Final Draft"

    def test_passing_threshold_resets_retry_count(self):
        """
        If threshold is met on first try, verify state.
        """
        state = MainState(input_text="test")
        state.cur_stage = "crs"
        state.cur_canonical_node = "ctx_critique"
        state.crs.ctx_critique = CanonicalNodeSchema(subskill_outputs=[], threshold=0.9) # High score
        state.crs.ctx_synthesis = CanonicalNodeSchema(subskill_outputs=[], aggregate_summary="Good Content")

        # Mocks
        config = MagicMock()
        deps = MagicMock()

        new_state = crs_supervisor_node(state, config, deps)
        
        assert new_state.crs.status == "done"
        assert new_state.context == "Good Content"
        assert new_state.crs.retry_count == 0
