import pytest
from tools.registry import get_tools

@pytest.mark.parametrize("tool_name", [
    "tavily_tool"
])
def test_get_individual_tools(tool_name):
    """Test that each registered tool can be retrieved individually."""
    tools = get_tools([tool_name])
    assert len(tools) == 1
    assert tools[0].name == tool_name

def test_get_multiple_tools():
    """Test retrieving the full suite of tools."""
    tool_names = ["tavily_tool"]
    tools = get_tools(tool_names)
    assert len(tools) == 1
    assert tools[0].name == "tavily_tool"

def test_get_tools_invalid():
    """Test error on invalid tool."""
    with pytest.raises(KeyError):
        get_tools(["unknown_tool"])
