from langgraph.graph import StateGraph, END, START
from .state_types import MainState
from .context.builder import context_subgraph_builder
from .psych.builder import psych_subgraph_builder
from .response.builder import response_subgraph_builder

def build_graph():
    builder = StateGraph(MainState)
    context_subgraph = context_subgraph_builder()
    psych_subgraph = psych_subgraph_builder()
    response_subgraph = response_subgraph_builder()

    builder.add_node("context_subgraph", context_subgraph)
    builder.add_node("psych_subgraph", psych_subgraph)
    builder.add_node("response_subgraph", response_subgraph)

    builder.add_edge(START, "context_subgraph")
    builder.add_edge("context_subgraph", "psych_subgraph")
    builder.add_edge("psych_subgraph", "response_subgraph")
    builder.add_edge("response_subgraph", END)

    return builder.compile()