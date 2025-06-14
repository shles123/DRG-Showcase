from langgraph.graph import StateGraph, END, START
from ..state_types import MainState
from .nodes import (
    pdms_supervisor_node,
    stage_classifier_node,
    nudge_recommendation_node,
    critique_psych_node
)

def psych_subgraph_builder():
    psych_subgraph = StateGraph(MainState)

    psych_subgraph.add_node("pdms_supervisor_node", pdms_supervisor_node)
    psych_subgraph.add_node("stage_classifier_node", stage_classifier_node)
    psych_subgraph.add_node("nudge_recommendation_node", nudge_recommendation_node)
    psych_subgraph.add_node("critique_psych_node", critique_psych_node)

    psych_subgraph.set_entry_point("pdms_supervisor_node")
    return psych_subgraph.compile()