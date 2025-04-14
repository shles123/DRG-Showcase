from langgraph.graph import StateGraph, END, START
from .types import Main_State, CRS_State
from .nodes import (
    context_node,
    crs_supervisor_node,
    research_node,
    synthesize_node,
    critique_node
)

def context_subgraph_builder():
    context_subgraph = StateGraph(CRS_State)

    context_subgraph.add_node("crs_supervisor_node", crs_supervisor_node)
    context_subgraph.add_node("research_node", research_node)
    context_subgraph.add_node("synthesize_node", synthesize_node)
    context_subgraph.add_node("critique_node", critique_node)


    context_subgraph.set_entry_point("crs_supervisor_node")
    return context_subgraph.compile()

def build_graph():
    builder = StateGraph(Main_State)
    context_subgraph = context_subgraph_builder()

    builder.add_node("context_node", context_node)
    builder.add_node("context_subgraph", context_subgraph)

    builder.add_edge(START, "context_node")
    builder.add_edge("context_node", "context_subgraph")
    builder.add_edge("context_subgraph", END)

    return builder.compile()