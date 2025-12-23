import logging
import time
import json
from datetime import datetime

from langchain_core.messages import HumanMessage, SystemMessage

from utils.logger import get_logger
from core.loader import load_split_prompt, get_global_system_context
from utils.metrics import extract_token_metrics
from prompts.aggregator import prepare_aggregator_variables
from llms.factory import create_llm
from llms.factory import create_llm
from core.constants import FLASH_MODEL, DEFAULT_TEMPERATURE, CRITIQUE_NODE_NAMES
from graph.state import MainState

logger = get_logger(__name__)
llm_tracer = logging.getLogger("llm_tracer")

def aggregator_node(state: MainState) -> MainState:
    logger.info(
        "Aggregator node entered",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )
    
    try:
        stage_state = getattr(state, state.cur_stage)
        canonical_output = getattr(stage_state, state.cur_canonical_node)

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
        
        # Prepare Variables & Load Split Prompt
        variables = prepare_aggregator_variables(state, canonical_output.subskill_outputs)
        sys_instruction, user_data = load_split_prompt("templates/aggregator_template.md", variables)
        
        global_context = get_global_system_context()
        
        logger.debug("Aggregator prompt prepared", extra={"canonical_node": state.cur_canonical_node})
        
        llm = create_llm(model=FLASH_MODEL, temperature=DEFAULT_TEMPERATURE)
        
        messages = [
            SystemMessage(content=global_context),
            HumanMessage(content=f"### INSTRUCTIONS ###\n{sys_instruction}\n\n### DATA ###\n{user_data}")
        ]
        
        # Execute & Measure Latency
        start = time.perf_counter()
        aggregated_result = llm.invoke(messages)
        duration = time.perf_counter() - start
        
        metrics = extract_token_metrics(aggregated_result)
        finish_reason = aggregated_result.response_metadata.get("finish_reason")
        fingerprint = aggregated_result.response_metadata.get("system_fingerprint")

        llm_tracer.info(json.dumps({
            "timestamp": datetime.now().isoformat(),
            "canonical_node": state.cur_canonical_node,
            "node": "aggregator",
            "model": FLASH_MODEL,
            "latency_sec": duration,
            "finish_reason": finish_reason,
            "fingerprint": fingerprint,
            "metrics": dict(metrics),
            "interaction": {
                "input": f"SYSTEM:\n{global_context}\n\n---\n\nHUMAN:\n### INSTRUCTIONS ###\n{sys_instruction}\n\n### DATA ###\n{user_data}",
                "output": aggregated_result.content
            }
        }))

        canonical_output.aggregate_summary = aggregated_result.content
        setattr(stage_state, state.cur_canonical_node, canonical_output)

    except Exception as e:
        raise
    logger.info(
        "Aggregator finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state
