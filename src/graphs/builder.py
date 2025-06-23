from langgraph.graph import StateGraph, END, START
from .state_types import MainState
from .crs.builder import context_subgraph_builder
from .pdms.builder import psych_subgraph_builder
from .rds.builder import response_subgraph_builder
from .nodes import crs_supervisor_node, planner_node

# def build_graph():
#     builder = StateGraph(MainState)
#     context_subgraph = context_subgraph_builder()
#     psych_subgraph = psych_subgraph_builder()
#     response_subgraph = response_subgraph_builder()

#     builder.add_node("context_subgraph", context_subgraph)
#     builder.add_node("psych_subgraph", psych_subgraph)
#     builder.add_node("response_subgraph", response_subgraph)

#     builder.add_edge(START, "context_subgraph")
#     builder.add_edge("context_subgraph", "psych_subgraph")
#     builder.add_edge("psych_subgraph", "response_subgraph")
#     builder.add_edge("response_subgraph", END)

#     return builder.compile()

def build_graph():
    builder = StateGraph(MainState)

    # start with checking current state - move to certain stage
    # within that stage, route to a canonical node

    builder.add_node("crs_supervisor", crs_supervisor_node)
    builder.add_node("planner", planner_node)
    builder.add_node("executor", None)

    builder.add_edge(START, "crs_supervisor")
    builder.add_edge("crs_supervisor", "planner")
    builder.add_edge("planner", "executor")
    builder.add_edge("executor", "crs_supervisor")

    return builder.compile()