from tools.tavily_tool import tavily_tool

TOOL_REGISTRY = {
    "tavily_tool": tavily_tool,
}
    
def get_tools(tool_names: list[str]) -> list:
    """Retrieve a list of tool callables from ``TOOL_REGISTRY``.

    Each name in ``tool_names`` must exist in ``TOOL_REGISTRY``. If any name is
    missing a ``KeyError`` is raised.  A list of the resolved tool callables is
    returned in the same order as ``tool_names``.
    """
    tools: list = []
    for name in tool_names:
        if name not in TOOL_REGISTRY:
            raise KeyError(f"Tool '{name}' not found in registry.")
        tools.append(TOOL_REGISTRY[name])
    return tools