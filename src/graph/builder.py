from langgraph.graph import StateGraph, END, START
from .types import MainState
from .nodes import (
    context_node,
    crs_supervisor_node,
    research_node,
    synthesize_node,
    critique_context_node,

    psych_dev_node,
    pdms_supervisor_node,
    stage_classifier_node,
    nudge_recommendation_node,
    critique_psych_node
)

def build_graph():
    builder = StateGraph(MainState)
    context_subgraph = context_subgraph_builder()

    builder.add_node("context_node", context_node)
    builder.add_node("context_subgraph", context_subgraph)

    builder.add_edge(START, "context_node")
    builder.add_edge("context_node", "context_subgraph")
    builder.add_edge("context_subgraph", END)

    return builder.compile()

def context_subgraph_builder():
    context_subgraph = StateGraph(MainState)

    context_subgraph.add_node("crs_supervisor_node", crs_supervisor_node)
    context_subgraph.add_node("research_node", research_node)
    context_subgraph.add_node("synthesize_node", synthesize_node)
    context_subgraph.add_node("critique_context_node", critique_context_node)

    context_subgraph.set_entry_point("crs_supervisor_node")
    return context_subgraph.compile()

# def psych_subgraph_builder():
#     psych_subgraph = StateGraph(PDMS_State)

#     psych_subgraph.add_node("pdms_supervisor_node", pdms_supervisor_node)
#     psych_subgraph.add_node("stage_classifier_node", stage_classifier_node)
#     psych_subgraph.add_node("nudge_recommendation_node", nudge_recommendation_node)
#     psych_subgraph.add_node("critique_psych_node", critique_psych_node)

#     psych_subgraph.set_entry_point("pdms_supervisor_node")
#     return psych_subgraph.compile()