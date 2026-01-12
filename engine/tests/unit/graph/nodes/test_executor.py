import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from graph.nodes.executor import process_single_subskill
from schemas.structures import SubskillSchema, ResearchDiscoverySchema, ContextualBriefSchema, ContextCritiqueSchema, CognitiveProfileSchema, InterventionStrategySchema, CritiquePsychAnalysisSchema, DraftCompositionSchema, FinalPolishSchema, CritiqueResponseSchema

# Use Real Objects for Data
TEST_SUBSKILL = SubskillSchema(skill_name="Test Skill", justification="Justification")

@pytest.fixture
def mock_state():
    state = MagicMock()
    state.cur_expert = "crp_research"
    return state

@pytest.mark.asyncio
@pytest.mark.parametrize("tools_available, expected_schema, mock_response_data", [
    # Case 1: Tools Available -> ResearchAgent used
    (
        ["tavily_tool"], 
        ResearchDiscoverySchema, 
        {
            "skill_name": "Test Skill", 
            "identified_topics": ["A"], 
            "sources": [{"title": "T", "url": "U"}], 
            "extracted_info": "Info"
        }
    ),
    # Case 2: No Tools -> Standard Structured LLM used
    (
        [], 
        CognitiveProfileSchema, 
        {
            "skill_name": "Test Skill",
            "stage_label": "3.0", 
            "developmental_signal": "Sig", 
            "reasoning": "Res"
        }
    )
])
async def test_process_subskill_paths(
    tools_available, 
    expected_schema, 
    mock_response_data,
    mock_state, 
    mock_llm_result
):
    """
    Parameterized test ensuring correct execution path based on tool availability.
    """
    # Create the expected Pydantic object (Real Object!)
    expected_output_obj = expected_schema(**mock_response_data)

    with patch("graph.nodes.executor.get_node_tools", return_value=tools_available), \
         patch("graph.nodes.executor.get_tools", return_value=[MagicMock()]), \
         patch("graph.nodes.executor.get_output_schema", return_value=expected_schema), \
         patch("graph.nodes.executor.build_node_messages", return_value=[]), \
         patch("graph.nodes.executor.create_llm") as mock_create_llm, \
         patch("graph.nodes.executor.ResearchAgent") as MockAgentClass, \
         patch("graph.nodes.executor.create_submission_tool"):

        if tools_available:
            # Setup Research Agent Mock
            mock_agent = AsyncMock()
            MockAgentClass.return_value.compile.return_value = mock_agent
            
            # Agent returns a dictionary with 'messages'
            mock_msg = MagicMock()
            mock_msg.tool_calls = [{
                "name": "Submit_Final_Report", 
                "args": mock_response_data
            }]
            mock_agent.ainvoke.return_value = {"messages": [mock_msg]}
        else:
            # Setup Standard LLM Mock
            mock_llm = AsyncMock()
            mock_create_llm.return_value.with_structured_output.return_value = mock_llm
            # Using the helper from conftest (though ainvoke returns dict usually in this graph)
            # The graph code does: result = await structured_llm.ainvoke(messages)
            # result["parsed"]
            mock_llm.ainvoke.return_value = {"parsed": expected_output_obj, "raw": MagicMock()}

        # ACT
        # Mock telemetry service
        mock_telemetry = MagicMock()
        result = await process_single_subskill(mock_state, TEST_SUBSKILL, 1, mock_telemetry)

        # ASSERT
        if tools_available:
            assert MockAgentClass.called
            # The result is serialized dict
            assert result["extracted_info"] == "Info"
        else:
            assert mock_create_llm.called
            assert result["stage_label"] == "3.0"


@pytest.mark.asyncio
async def test_process_subskill_fallback_json(mock_state):
    """
    Test fallback logic when Agent fails to call tool but returns JSON.
    """
    expected_data = {
        "skill_name": "Test Skill", 
        "identified_topics": [], 
        "sources": [], 
        "extracted_info": "Fallback Data"
    }
    
    with patch("graph.nodes.executor.get_node_tools", return_value=["tool"]), \
         patch("graph.nodes.executor.get_tools"), \
         patch("graph.nodes.executor.get_output_schema", return_value=ResearchSchema), \
         patch("graph.nodes.executor.build_node_messages"), \
         patch("graph.nodes.executor.create_llm"), \
         patch("graph.nodes.executor.ResearchAgent") as MockAgentClass, \
         patch("graph.nodes.executor.create_submission_tool"):

        # Setup Agent to return JSON text instead of tool call
        mock_agent = AsyncMock()
        MockAgentClass.return_value.compile.return_value = mock_agent
        
        mock_msg = MagicMock()
        mock_msg.tool_calls = []
        mock_msg.content = '```json\n{"skill_name": "Test Skill", "identified_topics": [], "sources": [], "extracted_info": "Fallback Data"}\n```'
        mock_agent.ainvoke.return_value = {"messages": [mock_msg]}

        # ACT
        # Mock telemetry service
        mock_telemetry = MagicMock()
        result = await process_single_subskill(mock_state, TEST_SUBSKILL, 1, mock_telemetry)

        # ASSERT
        assert result["extracted_info"] == "Fallback Data"
