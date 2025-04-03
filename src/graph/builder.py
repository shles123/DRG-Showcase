from langgraph.graph import StateGraph, END
from .types import State
from utils.routers import critique_context_router, critique_response_router
from .nodes import (
    context_node,
    # critique_context_node,
    # psychological_mapping_node,
    # response_node,
    # critique_response_node
)


def build_graph():
    builder = StateGraph(State)

    builder.add_node("context_node", context_node)
    # builder.add_node("critique_context_node", critique_context_node)
    # builder.add_node("psychological_mapping_node", psychological_mapping_node)
    # builder.add_node("response_node", response_node)
    # builder.add_node("critique_response_node", critique_response_node)

    builder.set_entry_point("context_node")
    # builder.add_edge("context_node", END)
    # builder.add_edge("context_node", "critique_context_node")
    # builder.add_conditional_edges("critique_context_node", critique_context_router, 
    #                             {"psychological_mapping_node": "psychological_mapping_node",
    #                                 "context_node": "context_node" })
    # builder.add_edge("psychological_mapping_node", "response_node")
    # builder.add_edge("response_node", "critique_response_node")
    # builder.add_conditional_edges("critique_response_node", critique_response_router,
    #                                 {"response_node": "response_node",
    #                                 "END": END })

    return builder.compile()