import logging
import time
from core.assembly import build_node_messages
from utils.logger import get_logger
from utils.metrics import extract_token_metrics
from llms.factory import create_llm
from graph.state import MainState
from schemas.structures import PlannerSchema
from graph.dependencies import AgentDependencies
from langchain_core.runnables import RunnableConfig
from core.constants import (
    FLASH_2_MODEL, 
    DEFAULT_TEMPERATURE, 
    PLANNER_MIN_SUBSKILLS, 
    PLANNER_MAX_SUBSKILLS
)

logger = get_logger(__name__)
llm_tracer = logging.getLogger("llm_tracer")


def planner_node(state: MainState, config: RunnableConfig, deps: AgentDependencies = None) -> MainState:
    deps = deps or AgentDependencies()
    state.step_order += 1
    
    logger.info(
        "Planner started task",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )

    try:
        # Build Messages via Assembly
        messages = build_node_messages(state, "planner")
        logger.debug("Planner prompt prepared", extra={"canonical_node": state.cur_canonical_node})
        
        # Create LLM via DI
        llm = deps.llm_factory.create(model=FLASH_2_MODEL, temperature=DEFAULT_TEMPERATURE)

        structured_llm = llm.with_structured_output(PlannerSchema, include_raw=True)
        
        # Invoke LLM
        start = time.perf_counter()
        result = structured_llm.invoke(messages)
        duration = time.perf_counter() - start
        
        parsed_output: PlannerSchema = result["parsed"]
        raw_message = result["raw"]

        metrics = extract_token_metrics(raw_message)
        finish_reason = raw_message.response_metadata.get("finish_reason")
        fingerprint = raw_message.response_metadata.get("system_fingerprint")
        
        deps.telemetry.capture(
            model_name=FLASH_2_MODEL,
            duration=duration,
            output_data=result,
            messages=messages,
            
            # additional kwargs
            node="planner", 
            canonical_node=state.cur_canonical_node,
            step_order=state.step_order,
            metrics=metrics,
            finish_reason=finish_reason,
            fingerprint=fingerprint
        )
        
        selected = parsed_output.selected_subskills[:PLANNER_MAX_SUBSKILLS]
        if len(selected) < PLANNER_MIN_SUBSKILLS:
            raise ValueError("Planner must select at least two subskills")

        state.selected_subskills = selected
    
    except Exception as e:
        raise

    logger.info(
        "Planner finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state
