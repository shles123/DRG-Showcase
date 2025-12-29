
import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage
from langgraph.graph import END
from agents.research import ResearchAgent

@pytest.fixture
def agent():
    llm = MagicMock()
    # Create simple agent with 2 max calls
    return ResearchAgent(llm, tools=[], max_tool_calls=2)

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