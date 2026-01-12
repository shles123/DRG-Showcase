

import pytest
import unittest
from unittest.mock import MagicMock
from graph.nodes.planner import planner_node
from schemas.structures import StrategicPlannerSchema
from graph.dependencies import AgentDependencies

@pytest.fixture
def mock_deps():
    llm_factory = MagicMock()
    executor_service = MagicMock()
    logger_service = MagicMock()
    return AgentDependencies(llm_factory, executor_service, logger_service)

def test_planner_validation_error(mock_deps):
    """Test that planner raises ValueError if too few subskills are selected."""
    
    # Setup
    mock_state = MagicMock()
    mock_state.cur_expert = "crp_research"
    # Need to set stage if logger uses it, otherwise it might fail on getattr
    mock_state.cur_phase = "crp"
    
    with unittest.mock.patch("graph.nodes.planner.build_node_messages"):
        # Mock LLM returning only 1 subskill (Minimum is 2 per constants usually)
        mock_structured = MagicMock()
        mock_deps.llm_factory.create.return_value.with_structured_output.return_value = mock_structured
        
        # Return schema with 1 subskill
        mock_parsed = StrategicPlannerSchema(selected_subskills=[{"skill_name": "A", "justification": "J"}])
        mock_structured.invoke.return_value = {"parsed": mock_parsed, "raw": MagicMock()}
        
        # Run & Assert
        mock_config = MagicMock()
        with pytest.raises(ValueError) as excinfo:
            planner_node(mock_state, mock_config, deps=mock_deps)
        
        assert "Planner must select at least two subskills" in str(excinfo.value)
