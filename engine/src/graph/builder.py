from redis.asyncio import Redis, ConnectionPool
from langgraph.graph import StateGraph, END, START
from functools import partial
from graph.state import MainState
from graph.nodes import *
from graph.dependencies import AgentDependencies
from llms.factory import RealLLMFactory
from core.interactions import RealTelemetryService
from graph.nodes.executor import RealExecutorService
from langgraph.checkpoint.redis import AsyncRedisSaver
from core.config import REDIS_URL

def build_graph(deps: AgentDependencies = None):
    if deps is None:
        deps = AgentDependencies(
            llm_factory=RealLLMFactory(),
            executor_service=RealExecutorService(),
            telemetry_service=RealTelemetryService()
        )
    builder = StateGraph(MainState)

    # Inject dependencies into Supervisors as well
    builder.add_node("global_supervisor", partial(global_supervisor_node, deps=deps))
    builder.add_node("crs_supervisor",    partial(crs_supervisor_node, deps=deps))
    builder.add_node("pdms_supervisor",   partial(pdms_supervisor_node, deps=deps))
    builder.add_node("rds_supervisor",    partial(rds_supervisor_node, deps=deps))

    builder.add_node("planner",           partial(planner_node, deps=deps))
    builder.add_node("executor",          partial(execute_skills_node, deps=deps))
    builder.add_node("aggregator",        partial(aggregator_node, deps=deps))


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


    pool = ConnectionPool.from_url(REDIS_URL, max_connections=20)
    redis_client = Redis(connection_pool=pool)
    checkpointer = AsyncRedisSaver(redis_client=redis_client)
    
    return builder.compile(checkpointer=checkpointer)