from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver
from graph.state import MainState
from graph.nodes import *

def build_graph():
    builder = StateGraph(MainState)

    builder.add_node("global_supervisor", global_supervisor_node)
    builder.add_node("crs_supervisor",    crs_supervisor_node)
    builder.add_node("pdms_supervisor",   pdms_supervisor_node)
    builder.add_node("rds_supervisor",    rds_supervisor_node)

    builder.add_node("planner",           planner_node)
    builder.add_node("executor",          execute_skills_node)
    builder.add_node("aggregator",        aggregator_node)

    builder.add_edge(START, "global_supervisor")

    builder.add_conditional_edges(
        "global_supervisor",
        lambda state: state.cur_stage,   # NOTE: returns "crs" | "pdms" | "rds" | "done"
        {
            "crs":  "crs_supervisor",
            "pdms": "pdms_supervisor",
            "rds":  "rds_supervisor",
            "done": END,
        }
    )

    builder.add_conditional_edges(
        "crs_supervisor",
        lambda state: "done" if state.crs.status == "done" else "in_progress",
        {
            "done": "global_supervisor",
            "in_progress": "planner"
        }
    )

    builder.add_conditional_edges(
        "pdms_supervisor",
        lambda s: "done" if s.pdms.status == "done" else "in_progress",
        {
            "done":        "global_supervisor",
            "in_progress": "planner",
        }
    )

    builder.add_conditional_edges(
        "rds_supervisor",
        lambda s: "done" if s.rds.status == "done" else "in_progress",
        {
            "done":        "global_supervisor",
            "in_progress": "planner",
        }
    )
    
    
    builder.add_edge("planner", "executor")
    builder.add_edge("executor",          "aggregator")
    builder.add_conditional_edges(
        "aggregator",
        lambda s: s.cur_stage,              # NOTE: route back to supervisor of cur_stage
        {
            "crs": "crs_supervisor", 
            "pdms": "pdms_supervisor",
            "rds":  "rds_supervisor",
        }
    )


    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)