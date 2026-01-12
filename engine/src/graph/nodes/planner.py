import logging
import time
from core.assembly import build_node_messages
from utils.logger import get_logger
from utils.metrics import extract_token_metrics
from graph.state import MainState
from schemas.structures import StrategicPlannerSchema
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
        extra={"expert": state.cur_expert, "phase": state.cur_phase},
    )

    try:
        # Build Messages via Assembly
        messages = build_node_messages(state, "planner")
        logger.debug("Planner prompt prepared", extra={"expert": state.cur_expert})
        
        # Create LLM via DI
        llm = deps.llm_factory.create(model=FLASH_2_MODEL, temperature=DEFAULT_TEMPERATURE)

        structured_llm = llm.with_structured_output(StrategicPlannerSchema, include_raw=True)
        
        # Invoke LLM
        start = time.perf_counter()
        result = structured_llm.invoke(messages)
        duration = time.perf_counter() - start
        
        parsed_output: StrategicPlannerSchema = result["parsed"]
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
            expert=state.cur_expert,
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
        extra={"Expert": state.cur_expert},
    )
    return state
