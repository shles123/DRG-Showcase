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
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )
    
    try:
        field_name = get_node_config(state.cur_canonical_node).output_field
        
        stage_state = getattr(state, state.cur_stage)
        canonical_output = getattr(stage_state, field_name)

        # 1. Pre-calculate rigid threshold for critique nodes (fallback/guideline)
        if state.cur_canonical_node in CRITIQUE_NODE_NAMES:
            individual_thresholds = []
            logger.debug("Extracting critique thresholds", extra={"canonical_node": state.cur_canonical_node})
            
            for output in canonical_output.subskill_outputs:
                if 'threshold' in output:
                    individual_thresholds.append(output['threshold'])
                else:
                    skill_name = output.get('skill_name', 'Unknown')
                    logger.warning("Threshold missing from critique output", extra={"skill_name": skill_name})
            
            if individual_thresholds:
                avg_threshold = sum(individual_thresholds) / len(individual_thresholds)
                canonical_output.threshold = avg_threshold
                logger.info("Calculated preliminary average critique threshold", extra={"threshold": avg_threshold})
            else:
                logger.error("No critique thresholds found; defaulting to 0.0")
                canonical_output.threshold = 0.0
        

        # 2. Prepare Prompt
        messages = build_node_messages(state, "aggregator", subskill_outputs=canonical_output.subskill_outputs)
        logger.debug("Aggregator prompt prepared", extra={"canonical_node": state.cur_canonical_node})
        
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
            canonical_node=state.cur_canonical_node,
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
        canonical_output.aggregator = parsed_output
        
        # Sync legacy fields
        canonical_output.aggregate_summary = parsed_output.summary
        
        # Update threshold if the LLM provided a specific score (intelligence override)
        if parsed_output.score is not None:
            canonical_output.threshold = parsed_output.score
            logger.info("Updated threshold from Aggregator judgment", extra={"new_threshold": parsed_output.score})

        setattr(stage_state, field_name, canonical_output)

    except Exception as e:
        logger.error("Error in Aggregator Node", extra={"error": str(e)})
        raise e

    logger.info(
        "Aggregator finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state
