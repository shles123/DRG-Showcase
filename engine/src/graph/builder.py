from redis.asyncio import Redis, ConnectionPool
from langgraph.graph import StateGraph, END, START
from functools import partial
from graph.state import MainState
from graph.nodes import (
    global_supervisor_node,
    crp_supervisor_node,
    pdmp_supervisor_node,
    rgp_supervisor_node,
    planner_node,
    execute_skills_node,
    aggregator_node,
)
from graph.dependencies import AgentDependencies
from core.interactions import RealTelemetryService
from graph.nodes.executor import RealExecutorService
from langgraph.checkpoint.redis import AsyncRedisSaver
from core.config import REDIS_URL, REDIS_MAX_CONNECTIONS

def build_graph(deps: AgentDependencies = None):
    if deps is None:
        deps = AgentDependencies(
            executor_service=RealExecutorService(),
            telemetry_service=RealTelemetryService()
        )
    builder = StateGraph(MainState)

    # Inject dependencies into Supervisors as well
    builder.add_node("global_supervisor", partial(global_supervisor_node, deps=deps))
    builder.add_node("crp_supervisor",    partial(crp_supervisor_node, deps=deps))
    builder.add_node("pdmp_supervisor",   partial(pdmp_supervisor_node, deps=deps))
    builder.add_node("rgp_supervisor",    partial(rgp_supervisor_node, deps=deps))

    builder.add_node("planner",           partial(planner_node, deps=deps))
    builder.add_node("executor",          partial(execute_skills_node, deps=deps))
    builder.add_node("aggregator",        partial(aggregator_node, deps=deps))


    builder.add_edge(START, "global_supervisor")

    builder.add_conditional_edges(
        "global_supervisor",
        lambda state: state.cur_phase,   # NOTE: returns "crp" | "pdmp" | "rgp" | "done"
        {
            "crp":  "crp_supervisor",
            "pdmp": "pdmp_supervisor",
            "rgp":  "rgp_supervisor",
            "done": END,
        }
    )

    builder.add_conditional_edges(
        "crp_supervisor",
        lambda state: "done" if state.crp.status == "done" else "in_progress",
        {
            "done": "global_supervisor",
            "in_progress": "planner"
        }
    )

    builder.add_conditional_edges(
        "pdmp_supervisor",
        lambda s: "done" if s.pdmp.status == "done" else "in_progress",
        {
            "done":        "global_supervisor",
            "in_progress": "planner",
        }
    )

    builder.add_conditional_edges(
        "rgp_supervisor",
        lambda s: "done" if s.rgp.status == "done" else "in_progress",
        {
            "done":        "global_supervisor",
            "in_progress": "planner",
        }
    )
    
    
    builder.add_edge("planner", "executor")
    builder.add_edge("executor",          "aggregator")
    builder.add_conditional_edges(
        "aggregator",
        lambda s: s.cur_phase,              # NOTE: route back to supervisor of cur_phase
        {
            "crp": "crp_supervisor", 
            "pdmp": "pdmp_supervisor",
            "rgp":  "rgp_supervisor",
        }
    )


    pool = ConnectionPool.from_url(REDIS_URL, max_connections=REDIS_MAX_CONNECTIONS)
    redis_client = Redis(connection_pool=pool)
    checkpointer = AsyncRedisSaver(redis_client=redis_client)
    
    return builder.compile(checkpointer=checkpointer)