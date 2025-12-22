import logging
import asyncio
import time
import json

from prompts.planner_prompt import build_planner_prompt
from utils.logging_utils import get_logger
from utils.prompt_utils import load_subskill
from utils.token_metrics_util import extract_token_metrics
from prompts.executor_prompt import build_executor_prompt
from prompts.aggregator_prompt import build_aggregator_prompt
from tools.tool_loader import get_tools
from agents.research_agent import create_research_agent
from tools.submission_tool import create_submission_tool
from llms.llm import create_llm
from langchain_core.messages import HumanMessage
from graph.state_types import MainState
from typing import Callable, Any
from datetime import datetime
from parsers import *



logger = get_logger(__name__)
llm_tracer = logging.getLogger("llm_tracer")

def global_supervisor_node(state: MainState) -> MainState:
    logger.info("Global supervisor entered", extra={"cur_stage": state.cur_stage})
    
    if state.cur_stage == "crs" and state.crs.status == "done":
        state.cur_stage = "pdms"
    elif state.cur_stage == "pdms" and state.pdms.status == "done":
        state.cur_stage = "rds"
    elif state.cur_stage == "rds" and state.rds.status == "done":
        state.cur_stage = "done"

    logger.info(
        "Global supervisor finished",
        extra={"next_stage": state.cur_stage},
    )
    return state


def crs_supervisor_node(state: MainState) -> MainState:
    logger.info("CRS supervisor entered", extra={"cur_stage": state.cur_stage, "canonical_node": state.cur_canonical_node})

    if state.cur_canonical_node is None:
        state.cur_canonical_node = "ctx_research"
        state.crs.status = "in_progress"
        return state

    if state.cur_canonical_node == "ctx_research":
        state.cur_canonical_node = "ctx_synthesis"

    elif state.cur_canonical_node == "ctx_synthesis":
        state.cur_canonical_node = "ctx_critique"

    elif state.cur_canonical_node == "ctx_critique":
        critique_node = getattr(state.crs, 'ctx_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        if threshold >= 0.65:
            logger.info("CRS critique threshold met", extra={"threshold": threshold})
            state.crs.status = "done"
            state.cur_canonical_node = None # update cur_canonical_node when stage is finished
            state.context = state.crs.ctx_synthesis.aggregate_summary
        else:
            logger.warning("CRS critique threshold too low", extra={"threshold": threshold})
            state.cur_canonical_node = "ctx_research"

    else:
        raise ValueError(f"Unexpected CRS step: {state.cur_canonical_node}")
    logger.info(
        "CRS supervisor exiting",
        extra={"next_canonical_node": state.cur_canonical_node},
    )
    return state


def pdms_supervisor_node(state: MainState) -> MainState:
    logger.info("PDMS supervisor entered", extra={"canonical_node": state.cur_canonical_node})

    if state.cur_canonical_node is None:
        state.cur_canonical_node = "psy_classifier"
        state.pdms.status = "in_progress"
        return state

    if state.cur_canonical_node == "psy_classifier":
        state.cur_canonical_node = "psy_nudge"

    elif state.cur_canonical_node == "psy_nudge":
        state.cur_canonical_node = "psy_critique"

    elif state.cur_canonical_node == "psy_critique":
        critique_node = getattr(state.pdms, 'psy_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        if threshold >= 0.65:
            logger.info("PDMS critique threshold met", extra={"threshold": threshold})
            state.pdms.status = "done"
            state.cur_canonical_node = None # update cur_canonical_node to None when stage is finished
            state.psy_analysis = state.pdms.psy_classifier.aggregate_summary
            state.psy_nudge = state.pdms.psy_nudge.aggregate_summary
        else:
            logger.warning("PDMS critique threshold too low", extra={"threshold": threshold})
            state.cur_canonical_node = "psy_classifier"

    else:
        raise ValueError(f"Unexpected PDMS step: {state.cur_canonical_node}")
    logger.info(
        "PDMS supervisor exiting",
        extra={"next_canonical_node": state.cur_canonical_node},
    )
    return state

def rds_supervisor_node(state: MainState) -> MainState:
    logger.info("RDS supervisor entered", extra={"canonical_node": state.cur_canonical_node})

    if state.cur_canonical_node is None:
        state.cur_canonical_node = "draft_generator"
        state.rds.status = "in_progress"
        return state

    if state.cur_canonical_node == "draft_generator":
        state.cur_canonical_node = "draft_finalizer"

    elif state.cur_canonical_node == "draft_finalizer":
        state.cur_canonical_node = "draft_critique"

    elif state.cur_canonical_node == "draft_critique":
        critique_node = getattr(state.rds, 'draft_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        if threshold >= 0.65:
            logger.info("RDS critique threshold met", extra={"threshold": threshold})
            state.rds.status = "done"
            state.response = state.rds.draft_finalizer.aggregate_summary
        else:
            logger.warning("RDS critique threshold too low", extra={"threshold": threshold})
            state.cur_canonical_node = "draft_generator"

    else:
        raise ValueError(f"Unexpected RDMS step: {state.cur_canonical_node}")
    logger.info(
        "RDS supervisor exiting",
        extra={"next_canonical_node": state.cur_canonical_node},
    )
    return state

def planner_node(state: MainState) -> Callable:
    logger.info(
        "Planner started task",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )

    try:
        cur_canonical_node = state.cur_canonical_node
        prompt = build_planner_prompt(state, cur_canonical_node)
        logger.debug("Planner prompt prepared", extra={"canonical_node": state.cur_canonical_node})
        
        llm = create_llm(model="gemini-2.5-flash", temperature=0)
        structured_llm = llm.with_structured_output(PlannerOutput, include_raw=True)
        
        start = time.perf_counter()
        result = structured_llm.invoke(prompt)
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
            "model": "gemini-2.5-flash",
            "latency_sec": duration,
            "finish_reason": finish_reason,
            "fingerprint": fingerprint,
            "metrics": metrics,
            "interaction": {
                "input": str(prompt),
                "output": raw_message.content
            }
        }))
        
        selected = parsed_output.selected_subskills[:3]
        if len(selected) < 2:
            raise ValueError("Planner must select at least two subskills")

        state.selected_subskills = selected
    
    except Exception as e:
        raise

    logger.info(
        "Planner finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state


async def process_single_subskill(state: MainState, selected_skill: Any, order: int) -> dict:
    """
    Helper function to process a single subskill asynchronously.
    """
    logger.info(
        "Processing subskill",
        extra={"skill_name": selected_skill.skill_name, "order": order},
    )
    
    try:
        metadata = load_subskill(state.cur_stage, state.cur_canonical_node, selected_skill.skill_name)
        pydantic_class = OUTPUT_SCHEMA_REGISTRY[metadata["output_schema"]]
        
        logger.debug("Executor prompt prepared", extra={"canonical_node": state.cur_canonical_node})

        # --- PATH A: RESEARCH (Tools + Schema) ---
        if metadata.get("requires_tool", False):
            raw_prompt = build_executor_prompt(state, metadata, justification=selected_skill.justification)
            
            submission_tool = create_submission_tool(pydantic_class)
            search_tools = get_tools(metadata["tool_names"])
            tools = [submission_tool] + search_tools
            
            agent_llm = create_llm(model="gemini-2.5-flash", temperature=0)
            research_agent = create_research_agent(agent_llm, tools, max_tool_calls=1)
            
            initial_state = {"messages": [HumanMessage(content=raw_prompt)]}
            
            start = time.perf_counter()
            final_state = await research_agent.ainvoke(initial_state)
            duration = time.perf_counter() - start
            
            last_msg = final_state["messages"][-1]
            tool_output = last_msg.content # Default fallback
            
            if last_msg.tool_calls and last_msg.tool_calls[0]["name"] == "Submit_Final_Report":
                tool_args = last_msg.tool_calls[0]["args"]
                response = pydantic_class(**tool_args)
                tool_output = str(tool_args)
            else:
                logger.warning("Agent did not call Submit_Final_Report. Attempting fallback parse.", extra={"content": last_msg.content})
                # Optional: Try to parse raw JSON if the agent was lazy
                raise ValueError("Agent failed to submit final report via tool.")

            # Metrics
            metrics = extract_token_metrics(last_msg)
            finish_reason = last_msg.response_metadata.get("finish_reason")
            fingerprint = last_msg.response_metadata.get("system_fingerprint")

            llm_tracer.info(json.dumps({
                "timestamp": datetime.now().isoformat(),
                "canonical_node": state.cur_canonical_node,
                "node": "executor",
                "subskill": selected_skill.skill_name,
                "model": "gemini-2.5-flash",
                "latency_sec": duration,
                "finish_reason": finish_reason,
                "fingerprint": fingerprint,
                "metrics": metrics,
                "interaction": {
                    "input": raw_prompt,
                    "output": tool_output
                }
            }))

        # --- PATH B: STANDARD (Structured Output) ---
        else:
            raw_prompt = build_executor_prompt(state, metadata, justification=selected_skill.justification)
            llm = create_llm(model="gemini-2.5-flash", temperature=0)
            structured_llm = llm.with_structured_output(pydantic_class, include_raw=True)
            
            start = time.perf_counter()
            result = await structured_llm.ainvoke(raw_prompt)
            duration = time.perf_counter() - start
            
            response = result["parsed"]
            raw_message = result["raw"]
            
            # Log Standard
            metrics = extract_token_metrics(raw_message)
            finish_reason = raw_message.response_metadata.get("finish_reason")
            fingerprint = raw_message.response_metadata.get("system_fingerprint")

            llm_tracer.info(json.dumps({
                "timestamp": datetime.now().isoformat(),
                "canonical_node": state.cur_canonical_node,
                "node": "executor",
                "subskill": selected_skill.skill_name,
                "model": "gemini-2.5-flash",
                "latency_sec": duration,
                "finish_reason": finish_reason,
                "fingerprint": fingerprint,
                "metrics": metrics,
                "interaction": {
                    "input": raw_prompt,
                    "output": raw_message.content
                }
            }))

        logger.debug("Skill execution complete", extra={"skill_name": selected_skill.skill_name})
        
        # Convert BaseModel to dict before storing
        if hasattr(response, 'model_dump'):
            serialized_response = response.model_dump()
        else:
            serialized_response = response.dict()

        return serialized_response

    except Exception as e:
        logger.error(
            f"Error executing subskill {selected_skill.skill_name}", 
            extra={"error": str(e)}
        )
        return {
            "skill_name": selected_skill.skill_name,
            "error": str(e),
            "status": "failed"
        }


async def execute_skills_node(state: MainState) -> MainState:
    logger.info(
        "Executor started task",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )
    
    try:
        # Create tasks for all subskills
        tasks = [
            process_single_subskill(state, selected_skill, i + 1)
            for i, selected_skill in enumerate(state.selected_subskills)
        ]
        
        # Run them in parallel
        results = await asyncio.gather(*tasks)

        logger.info(
            "Completed executing subskills",
            extra={"canonical_node": state.cur_canonical_node, "num_outputs": len(results)},
        )

        output = CanonicalNodeOutput(subskill_outputs=results)
        stage = state.cur_stage
        substate = getattr(state, stage)
        setattr(substate, state.cur_canonical_node, output)

    except Exception as e:
        raise

    logger.info(
        "Executor finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state

def aggregator_node(state: MainState) -> MainState:
    logger.info(
        "Aggregator node entered",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )
    
    try:
        stage_state = getattr(state, state.cur_stage)
        canonical_output = getattr(stage_state, state.cur_canonical_node)

        if state.cur_canonical_node in ["ctx_critique", "psy_critique", "draft_critique"]:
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
        
        prompt = build_aggregator_prompt(state, canonical_output.subskill_outputs)
        logger.debug("Aggregator prompt prepared", extra={"canonical_node": state.cur_canonical_node})
        
        llm = create_llm(model="gemini-2.5-flash", temperature=0)

        
        # Execute & Measure Latency
        start = time.perf_counter()
        aggregated_result = llm.invoke(prompt)
        duration = time.perf_counter() - start
        
        metrics = extract_token_metrics(aggregated_result)
        finish_reason = aggregated_result.response_metadata.get("finish_reason")
        fingerprint = aggregated_result.response_metadata.get("system_fingerprint")

        llm_tracer.info(json.dumps({
            "timestamp": datetime.now().isoformat(),
            "canonical_node": state.cur_canonical_node,
            "node": "aggregator",
            "model": "gemini-2.5-flash",
            "latency_sec": duration,
            "finish_reason": finish_reason,
            "fingerprint": fingerprint,
            "metrics": dict(metrics),
            "interaction": {
                "input": str(prompt),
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
