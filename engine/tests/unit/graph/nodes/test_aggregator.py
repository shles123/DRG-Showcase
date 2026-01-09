
import pytest
import unittest
from unittest.mock import MagicMock
from graph.nodes.aggregator import aggregator_node
from schemas.structures import AggregatorSchema, CanonicalNodeSchema
from graph.dependencies import AgentDependencies

@pytest.fixture
def mock_state():
    state = MagicMock()
    state.cur_canonical_node = "ctx_research"
    state.cur_stage = "crs"
    
    # Setup substate
    state.crs = MagicMock()
    # Create the canonical output object that lives on the state
    canon_output = CanonicalNodeSchema(subskill_outputs=[])
    state.crs.ctx_research = canon_output
    
    return state

@pytest.fixture
def mock_deps():
    llm_factory = MagicMock()
    executor_service = MagicMock()
    logger_service = MagicMock()
    return AgentDependencies(llm_factory, executor_service, telemetry_service=logger_service)

def test_aggregator_node_success(mock_state, mock_deps):
    """Test standard aggregation flow."""
    
    with unittest.mock.patch("graph.nodes.aggregator.get_node_config") as mock_config:
        mock_config.return_value.output_field = "ctx_research"
        
        # Setup LLM Response via Deps
        mock_structured = MagicMock()
        mock_deps.llm_factory.create.return_value.with_structured_output.return_value = mock_structured
        
        mock_parsed = AggregatorSchema(
            summary="Final Summary", 
            key_insights=["A", "B"], 
            verdict=None, 
            score=None
        )
        mock_structured.invoke.return_value = {"parsed": mock_parsed, "raw": MagicMock()}

        # Run with Deps
        mock_config_arg = MagicMock()
        result_state = aggregator_node(mock_state, mock_config_arg, deps=mock_deps)
        
        # Assert
        output_obj = result_state.crs.ctx_research
        assert output_obj.aggregate_summary == "Final Summary"
        assert output_obj.aggregator.key_insights == ["A", "B"]
        
        # Verify Logger
        assert mock_deps.telemetry.capture.called


def test_aggregator_critique_threshold(mock_state, mock_deps):
    """Test critique threshold calculation."""
    # Setup Config to mimic a critique node
    mock_state.cur_canonical_node = "ctx_critique"
    state_output = CanonicalNodeSchema(subskill_outputs=[
        {"skill_name": "A", "threshold": 0.8},
        {"skill_name": "B", "threshold": 0.6}
    ])
    mock_state.crs.ctx_critique = state_output
    
    with unittest.mock.patch("graph.nodes.aggregator.get_node_config") as mock_config, \
         unittest.mock.patch("graph.nodes.aggregator.CRITIQUE_NODE_NAMES", ["ctx_critique"]):
        
        mock_config.return_value.output_field = "ctx_critique"
        
        # Setup LLM (Simple pass-through)
        mock_structured = MagicMock()
        mock_deps.llm_factory.create.return_value.with_structured_output.return_value = mock_structured
        mock_parsed = AggregatorSchema(summary="Critique Summary", key_insights=[])
        mock_structured.invoke.return_value = {"parsed": mock_parsed, "raw": MagicMock()}
        
        # Run
        mock_config_arg = MagicMock()
        result_state = aggregator_node(mock_state, mock_config_arg, deps=mock_deps)
    
    # Assert
    # Average of 0.8 and 0.6 is 0.7
    assert result_state.crs.ctx_critique.threshold == 0.7
