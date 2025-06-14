from langgraph.graph import StateGraph, END, START
from ..state_types import MainState
from .nodes import (
    rds_supervisor_node,
    draft_generator_node,
    critique_draft_node
)

def response_subgraph_builder():
    response_subgraph = StateGraph(MainState)

    response_subgraph.add_node("rds_supervisor_node", rds_supervisor_node)
    response_subgraph.add_node("draft_generator_node", draft_generator_node)
    response_subgraph.add_node("critique_draft_node", critique_draft_node)

    response_subgraph.set_entry_point("rds_supervisor_node")
    return response_subgraph.compile()