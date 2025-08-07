from langgraph.graph import StateGraph, END, START
from .state_types import MainState
from .nodes import (
    global_supervisor_node,
    crs_supervisor_node,
    planner_node,
    execute_skills_node,
    aggregator_node
)

def build_graph():
    builder = StateGraph(MainState)

    builder.add_node("global_supervisor", global_supervisor_node)
    builder.add_node("crs_supervisor",    crs_supervisor_node)
    builder.add_node("planner",           planner_node)
    builder.add_node("executor",          execute_skills_node)
    builder.add_node("aggregator",        aggregator_node)

    
    builder.add_edge(START, "global_supervisor")
    builder.add_edge("global_supervisor", "crs_supervisor")

    # Inside CRS: supervisor → planner → executor → back to supervisor

    # CORRECT VERSION BELOW!!!!!!!!!!!! using alternative for shorter agentic cycle

    # builder.add_conditional_edges(
    #     "crs_supervisor",
    #     lambda state: "done" if state.crs.status == "done" else "in_progress",
    #     {
    #         "done": "global_supervisor",
    #         "in_progress": "planner"
    #     }
    # )

    builder.add_conditional_edges(
        "crs_supervisor",
        lambda state: "done" if state.crs.status == "done" else "in_progress",
        {
            "done": END,
            "in_progress": "planner"
        }
    )
    
    
    builder.add_edge("planner", "executor")
    builder.add_edge("executor",          "aggregator")
    builder.add_edge("aggregator", "crs_supervisor")



    # 6) finally global can end
    # builder.add_edge("global_supervisor", END)

    return builder.compile()