import logging
import time
import json
from datetime import datetime
from typing import Callable

from langchain_core.messages import HumanMessage, SystemMessage

from prompts.planner import prepare_planner_variables
from utils.logger import get_logger
from core.loader import load_split_prompt, get_global_system_context
from utils.metrics import extract_token_metrics
from llms.factory import create_llm
from graph.state import MainState
from core.constants import (
    FLASH_MODEL, 
    DEFAULT_TEMPERATURE, 
    PLANNER_MIN_SUBSKILLS, 
    PLANNER_MAX_SUBSKILLS
)
from schemas.structures import PlannerSchema

logger = get_logger(__name__)
llm_tracer = logging.getLogger("llm_tracer")

def planner_node(state: MainState) -> Callable:
    logger.info(
        "Planner started task",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )

    try:
        cur_canonical_node = state.cur_canonical_node
        
        # Prepare Variables & Load Split Prompt
        variables = prepare_planner_variables(state, cur_canonical_node)
        sys_instruction, user_data = load_split_prompt("templates/planner_template.md", variables)
        
        # Construct Messages for Cache Hits: Global (System) | Instructions + Data (Human)
        global_context = get_global_system_context()
        
        messages = [
            SystemMessage(content=global_context),
            HumanMessage(content=f"### INSTRUCTIONS ###\n{sys_instruction}\n\n### DATA ###\n{user_data}")
        ]
        
        logger.debug("Planner prompt prepared", extra={"canonical_node": state.cur_canonical_node})
        
        llm = create_llm(model=FLASH_MODEL, temperature=DEFAULT_TEMPERATURE)
        structured_llm = llm.with_structured_output(PlannerSchema, include_raw=True)
        
        start = time.perf_counter()
        result = structured_llm.invoke(messages)
        duration = time.perf_counter() - start
        
        parsed_output = result["parsed"]
        raw_message = result["raw"]
        
        metrics = extract_token_metrics(raw_message)
        finish_reason = raw_message.response_metadata.get("finish_reason")
        fingerprint = raw_message.response_metadata.get("system_fingerprint")

        llm_tracer.info(json.dumps({
            "timestamp": datetime.now().isoformat(),
            "canonical_node": state.cur_canonical_node,
            "node": "planner",
            "model": FLASH_MODEL,
            "latency_sec": duration,
            "finish_reason": finish_reason,
            "fingerprint": fingerprint,
            "metrics": metrics,
            "interaction": {
                "input": f"SYSTEM:\n{global_context}\n\n---\n\nHUMAN:\n### INSTRUCTIONS ###\n{sys_instruction}\n\n### DATA ###\n{user_data}",
                "output": raw_message.content
            }
        }))
        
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
