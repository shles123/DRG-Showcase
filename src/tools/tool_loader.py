from tools.tavily_tool import tavily_tool

TOOL_REGISTRY = {
    "tavily_tool": tavily_tool,
}
    
def get_tools(tool_names: list[str]):
    """
    Fetches a tool callable from the registry based on the tool name.
    Raises KeyError if not found.
    """
    for tool in tool_names:
        if tool in TOOL_REGISTRY:
            return TOOL_REGISTRY[tool]
        raise KeyError(f"Tool '{tool}' not found in registry.")