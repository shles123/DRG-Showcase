
import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage
from langgraph.graph import END
from agents.research import ResearchAgent

@pytest.fixture
def agent(mock_telemetry):
    llm = MagicMock()
    # Create simple agent with 2 max calls
    return ResearchAgent(
        llm, 
        tools=[], 
        telemetry_service=mock_telemetry, 
        subskill="test_skill",
        step_order=1,
        max_tool_calls=2
    )

def test_should_continue_tools(agent):
    """Test standard tool call path."""
    msg = AIMessage(content="", tool_calls=[{"name": "tavily_tool", "args": {}, "id": "call_1"}])
    state = {"messages": [msg]}
    
    assert agent.should_continue(state) == "tools"

def test_should_continue_submission(agent):
    """Test explicit submission."""
    msg = AIMessage(content="", tool_calls=[{"name": "Submit_Final_Report", "args": {}, "id": "call_2"}])
    state = {"messages": [msg]}
    
    # explicit submission -> END
    assert agent.should_continue(state) == END

def test_should_continue_no_tools(agent):
    """Test chatter (no tools called)."""
    msg = AIMessage(content="Hello world")
    state = {"messages": [msg]}
    
    assert agent.should_continue(state) == END

def test_should_continue_limit_reached(agent):
    """Test hitting the limit (soft warning)."""
    # 3 messages with tools > max 2
    msgs = [
        AIMessage(content="", tool_calls=[{"name": "T1", "args": {}, "id": "1"}]),
        AIMessage(content="", tool_calls=[{"name": "T2", "args": {}, "id": "2"}]),
        AIMessage(content="", tool_calls=[{"name": "T3", "args": {}, "id": "3"}]),
    ]
    state = {"messages": msgs}
    
    # Should warn first ("finalized" state)
    assert agent.should_continue(state) == "finalized"

def test_should_continue_hard_stop(agent):
    """Test ignoring warning (hard stop)."""
    # 3 messages + 1 warning system message
    msgs = [
        AIMessage(content="", tool_calls=[{"name": "T1", "args": {}, "id": "1"}]),
        AIMessage(content="", tool_calls=[{"name": "T2", "args": {}, "id": "2"}]),
        AIMessage(content="", tool_calls=[{"name": "T3", "args": {}, "id": "3"}]),
        SystemMessage(content="You have reached your tool limit"), # The warning
        AIMessage(content="", tool_calls=[{"name": "T4", "args": {}, "id": "4"}]), # Agent kept going
    ]
    state = {"messages": msgs}
    
    # Check stop_warnings logic
    assert agent.should_continue(state) == END

def test_model_node_logs_tool_calls(agent, mock_telemetry):
    """Test that model_node captures formatted tool call strings in telemetry."""
    # Mock LLM response with tool call
    tool_call_msg = AIMessage(
        content="", 
        tool_calls=[{"name": "test_tool", "args": {"foo": "bar"}, "id": "call_1"}],
        response_metadata={"finish_reason": "tool_calls"}
    )
    agent.llm_with_tools.invoke.return_value = tool_call_msg
    
    state = {"messages": [HumanMessage(content="run")]}
    agent.model_node(state)
    
    # Verify telemetry capture was called
    assert mock_telemetry.capture.called
    
    # Verify proper string formatting was passed as output_data
    call_args = mock_telemetry.capture.call_args[1]
    assert "output_data" in call_args
    assert "[TOOL CALL] test_tool: {'foo': 'bar'}" in call_args["output_data"]
    assert call_args["subskill"] == "test_skill"
    assert call_args["step_order"] == 1