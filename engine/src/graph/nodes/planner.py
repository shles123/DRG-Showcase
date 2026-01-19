import logging
import time
from core.assembly import build_node_messages
from utils.logger import get_logger
from graph.state import MainState
from schemas.base import StrategicPlannerSchema
from graph.dependencies import AgentDependencies
from langchain_core.runnables import RunnableConfig
from core.constants import (
    PLANNER_MIN_SUBSKILLS, 
    PLANNER_MAX_SUBSKILLS
)
from llms.llm_manager import LLMManager

logger = get_logger(__name__)
llm_tracer = logging.getLogger("llm_tracer")


def planner_node(state: MainState, config: RunnableConfig, deps: AgentDependencies = None) -> MainState:
    deps = deps or AgentDependencies()
    state.step_order += 1
    
    logger.info(
        "Planner started task",
        extra={"expert": state.cur_expert, "phase": state.cur_phase},
    )

    try:
        # Build Messages via Assembly
        messages = build_node_messages(state, "planner")
        logger.debug("Planner prompt prepared", extra={"expert": state.cur_expert})
        
        # Use raw Gemini SDK via generate_with_schema (supports cached_content + tools)
        # model=None uses the active default model from LLMManager
        start = time.perf_counter()
        parsed_output, metadata = LLMManager().generate_with_schema(
            messages=messages,
            pydantic_class=StrategicPlannerSchema,
            model=None, 
        )
        duration = time.perf_counter() - start
        
        deps.telemetry.capture(
            model_name=metadata.get("model", "unknown"),
            duration=duration,
            output_data=parsed_output.model_dump(),
            messages=messages,
            
            # additional kwargs
            node="planner", 
            expert=state.cur_expert,
            step_order=state.step_order,
            metrics=metadata.get("usage_metadata", {}),
            cached=metadata.get("cached", False),
        )
        
        selected = parsed_output.selected_subskills[:PLANNER_MAX_SUBSKILLS]
        if len(selected) < PLANNER_MIN_SUBSKILLS:
            raise ValueError("Planner must select at least two subskills")

        state.selected_subskills = selected
    
    except Exception as e:
        raise

    logger.info(
        "Planner finished task",
        extra={"Expert": state.cur_expert},
    )
    return state
