from langgraph.graph import StateGraph, END, START
from ..state_types import MainState
from .nodes import (
    crs_supervisor_node,
    research_node,
    synthesize_node,
    critique_context_node,
)

def context_subgraph_builder():
    context_subgraph = StateGraph(MainState)

    context_subgraph.add_node("crs_supervisor_node", crs_supervisor_node)
    context_subgraph.add_node("research_node", research_node)
    context_subgraph.add_node("synthesize_node", synthesize_node)
    context_subgraph.add_node("critique_context_node", critique_context_node)

    context_subgraph.set_entry_point("crs_supervisor_node")
    return context_subgraph.compile()
