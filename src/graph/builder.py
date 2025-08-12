from langgraph.graph import StateGraph, END, START
from graph.state_types import MainState
from graph.nodes import (
    global_supervisor_node,
    crs_supervisor_node,
    pdms_supervisor_node,
    planner_node,
    execute_skills_node,
    aggregator_node
)

def build_graph():
    builder = StateGraph(MainState)

    builder.add_node("global_supervisor", global_supervisor_node)
    builder.add_node("crs_supervisor",    crs_supervisor_node)
    builder.add_node("pdms_supervisor",   pdms_supervisor_node)
    # builder.add_node("rds_supervisor",    rds_supervisor_node) 

    builder.add_node("planner",           planner_node)
    builder.add_node("executor",          execute_skills_node)
    builder.add_node("aggregator",        aggregator_node)

    
    builder.add_edge(START, "global_supervisor")


    builder.add_conditional_edges(
        "global_supervisor",
        lambda state: state.cur_stage,   # returns "crs" | "pdms" | "rds" | "done"
        {
            "crs":  "crs_supervisor",
            "pdms": "pdms_supervisor",
            #"rds":  "rds_supervisor",
            "done": END,
        }
    )

    ################################### Temp Code ####################

    builder.add_conditional_edges(
        "pdms_supervisor",
        lambda s: "done" if s.pdms.status == "done" else "in_progress",
        {
            "done":        END,
            "in_progress": "planner",
        }
    )


    # builder.add_conditional_edges(
    #     "crs_supervisor",
    #     lambda state: "done" if state.crs.status == "done" else "in_progress",
    #     {
    #         "done": "global_supervisor",
    #         "in_progress": "planner"
    #     }
    # )
    
    # # PDMS loop
    # builder.add_conditional_edges(
    #     "pdms_supervisor",
    #     lambda s: "done" if s.pdms.status == "done" else "in_progress",
    #     {
    #         "done":        "global_supervisor",
    #         "in_progress": "planner",
    #     }
    # )

    # # RDS loop
    # builder.add_conditional_edges(
    #     "rds_supervisor",
    #     lambda s: "done" if s.rds.status == "done" else "in_progress",
    #     {
    #         "done":        "global_supervisor",
    #         "in_progress": "planner",
    #     }
    # )
    
    
    builder.add_edge("planner", "executor")
    builder.add_edge("executor",          "aggregator")
    builder.add_conditional_edges(
        "aggregator",
        lambda s: s.cur_stage,              # route back to supervisor of cur_stage
        {
            "crs": "crs_supervisor", 
            "pdms": "pdms_supervisor",
            #"rds":  "rds_supervisor",
        }
    )

    

    return builder.compile()