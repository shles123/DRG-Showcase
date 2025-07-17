from langgraph.graph import StateGraph, END, START
from .state_types import MainState
from .nodes import (
    global_supervisor_node,
    crs_supervisor_node,
    planner_node
)

def build_graph():
    builder = StateGraph(MainState)

    builder.add_node("global_supervisor", global_supervisor_node)
    builder.add_node("crs_supervisor", crs_supervisor_node)
    builder.add_node("planner", planner_node)
    # builder.add_node("executor",          executor_node)

    
    builder.add_edge(START, "global_supervisor")
    builder.add_edge("global_supervisor", "crs_supervisor")

    # Inside CRS: supervisor → planner → executor → back to supervisor
    builder.add_edge("crs_supervisor", "planner")
    builder.add_edge("planner", END)
    # builder.add_edge("planner", "executor")
    # builder.add_edge("executor",          "crs_supervisor")

    # 5) once CRS supervisor sets status="done", it falls back here:
    # builder.add_edge("crs_supervisor",    "global_supervisor")

    # these lamda conditions are useful for edge connections
    # builder.add_edge("crs_supervisor",   "planner",           condition=lambda s: s.crs.status != "done")
    # builder.add_edge("crs_supervisor",   "global_supervisor", condition=lambda s: s.crs.status == "done")


    # 6) finally global can end
    # builder.add_edge("global_supervisor", END)

    return builder.compile()
