import time
from core.node_registry import get_node_config
from core.assembly import build_node_messages
from utils.logger import get_logger
from utils.metrics import extract_token_metrics
from core.constants import FLASH_2_MODEL, DEFAULT_TEMPERATURE, CRITIQUE_NODE_NAMES
from schemas.structures import AggregatorSchema
from graph.state import MainState
from graph.dependencies import AgentDependencies

logger = get_logger(__name__)

from langchain_core.runnables import RunnableConfig

def aggregator_node(state: MainState, config: RunnableConfig, deps: AgentDependencies = None) -> MainState:
    deps = deps or AgentDependencies()
    state.step_order += 1
    
    logger.info(
        "Aggregator node entered",
        extra={"cur_expert": state.cur_expert, "phase": state.cur_phase},
    )
    
    try:
        field_name = get_node_config(state.cur_expert).output_field
        
        cur_phase_state = getattr(state, state.cur_phase)
        expert_output = getattr(cur_phase_state, field_name)

        # 1. Pre-calculate rigid threshold for critique nodes (fallback/guideline)
        if state.cur_expert in CRITIQUE_NODE_NAMES:
            individual_thresholds = []
            logger.debug("Extracting critique thresholds", extra={"expert": state.cur_expert})
            
            for output in expert_output.subskill_outputs:
                if 'threshold' in output:
                    individual_thresholds.append(output['threshold'])
                else:
                    skill_name = output.get('skill_name', 'Unknown')
                    logger.warning("Threshold missing from critique output", extra={"skill_name": skill_name})
            
            if individual_thresholds:
                avg_threshold = sum(individual_thresholds) / len(individual_thresholds)
                expert_output.threshold = avg_threshold
                logger.info("Calculated preliminary average critique threshold", extra={"threshold": avg_threshold})
            else:
                logger.error("No critique thresholds found; defaulting to 0.0")
                expert_output.threshold = 0.0
        

        # 2. Prepare Prompt
        messages = build_node_messages(state, "aggregator", subskill_outputs=expert_output.subskill_outputs)
        logger.debug("Aggregator prompt prepared", extra={"expert": state.cur_expert})
        
        # 3. Execute LLM with Structured Output
        llm = deps.llm_factory.create(model=FLASH_2_MODEL, temperature=DEFAULT_TEMPERATURE)

        structured_llm = llm.with_structured_output(AggregatorSchema, include_raw=True)

        start = time.perf_counter()
        result = structured_llm.invoke(messages)
        duration = time.perf_counter() - start

        parsed_output: AggregatorSchema = result["parsed"]
        raw_response = result["raw"]

        # 4. Metrics & Logging
        metrics = extract_token_metrics(raw_response)
        finish_reason = raw_response.response_metadata.get("finish_reason")
        fingerprint = raw_response.response_metadata.get("system_fingerprint")

        deps.telemetry.capture(
            model_name=FLASH_2_MODEL,
            duration=duration,
            output_data=result, # Log full result including raw/parsed
            messages=messages,
            node="aggregator", 
            expert=state.cur_expert,
            step_order=state.step_order,
            metrics=metrics,
            finish_reason=finish_reason,
            fingerprint=fingerprint,
        )

        # 5. Update State
        if not parsed_output:
             logger.error("Failed to parse aggregator output", extra={"get_result": str(result)})
             raise ValueError("Aggregator failed to produce structured output")

        # Store the rich object
        expert_output.aggregator = parsed_output
        
        # Sync legacy fields
        expert_output.aggregate_summary = parsed_output.summary
        
        # Update threshold if the LLM provided a specific score (intelligence override)
        if parsed_output.score is not None:
            expert_output.threshold = parsed_output.score
            logger.info("Updated threshold from Aggregator judgment", extra={"new_threshold": parsed_output.score})

        setattr(cur_phase_state, field_name, expert_output)

    except Exception as e:
        logger.error("Error in Aggregator Node", extra={"error": str(e)})
        raise e

    logger.info(
        "Aggregator finished task",
        extra={"expert": state.cur_expert},
    )
    return state

