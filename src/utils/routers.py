from graph.types import State

def critique_context_router(state: State):
    if state["critique_context"]["threshold"] > .5:
        return "psychological_mapping_node"
    else:
        return "context_node"

def critique_response_router(state: State):
    if state["critique_response"]["threshold"] > .5:
        return "END"
    else:
        return "response_node"