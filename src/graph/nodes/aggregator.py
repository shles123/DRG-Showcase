import time
from core.node_registry import get_node_config
from core.assembly import build_node_messages
from utils.logger import get_logger
from utils.metrics import extract_token_metrics
from llms.factory import create_llm
from core.constants import FLASH_MODEL, DEFAULT_TEMPERATURE, CRITIQUE_NODE_NAMES
from core.interactions import log_interaction
from graph.state import MainState

logger = get_logger(__name__)

def aggregator_node(state: MainState) -> MainState:
    logger.info(
        "Aggregator node entered",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )
    
    try:
        field_name = get_node_config(state.cur_canonical_node).output_field
        
        stage_state = getattr(state, state.cur_stage)
        canonical_output = getattr(stage_state, field_name)

        if state.cur_canonical_node in CRITIQUE_NODE_NAMES:
            individual_thresholds = []
            logger.debug("Extracting critique thresholds", extra={"canonical_node": state.cur_canonical_node})
            
            for output in canonical_output.subskill_outputs:
                if 'threshold' in output:
                    individual_thresholds.append(output['threshold'])
                    skill_name = output.get('skill_name', 'Unknown')
                    logger.debug("Critique subskill threshold", extra={"skill_name": skill_name, "threshold": output['threshold']})
                else:
                    skill_name = output.get('skill_name', 'Unknown')
                    logger.warning("Threshold missing from critique output", extra={"skill_name": skill_name})
            
            if individual_thresholds:
                avg_threshold = sum(individual_thresholds) / len(individual_thresholds)
                canonical_output.threshold = avg_threshold
                logger.info("Calculated average critique threshold", extra={"threshold": avg_threshold})
            else:
                logger.error("No critique thresholds found; defaulting to 0.0")
                canonical_output.threshold = 0.0
        

        messages = build_node_messages(state, "aggregator", subskill_outputs=canonical_output.subskill_outputs)
        
        logger.debug("Aggregator prompt prepared", extra={"canonical_node": state.cur_canonical_node})
        
        llm = create_llm(model=FLASH_MODEL, temperature=DEFAULT_TEMPERATURE)
        
        # Execute & Measure Latency
        start = time.perf_counter()
        aggregated_result = llm.invoke(messages)
        duration = time.perf_counter() - start

        metrics = extract_token_metrics(aggregated_result)
        finish_reason = aggregated_result.response_metadata.get("finish_reason")
        fingerprint = aggregated_result.response_metadata.get("system_fingerprint")

        log_interaction(
            model_name=FLASH_MODEL,
            duration=duration,
            output_data=aggregated_result,
            messages=messages,
            
            # additional kwargs
            node="aggregator", 
            canonical_node=state.cur_canonical_node,
            metrics=metrics,
            finish_reason=finish_reason,
            fingerprint=fingerprint
        )

        canonical_output.aggregate_summary = aggregated_result.content
        setattr(stage_state, field_name, canonical_output)

    except Exception as e:
        raise
    logger.info(
        "Aggregator finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state
