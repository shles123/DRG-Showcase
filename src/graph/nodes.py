from parsers import *
from prompts.planner_prompt import build_planner_prompt
from graph.state_types import MainState
from typing import Callable, Any
from llms.llm import create_openai_llm
from utils.logging_utils import get_logger
from utils.subskill_utils import load_subskill
from prompts.executor_prompt import build_executor_prompt
from prompts.aggregator_prompt import build_aggregator_prompt
from tools.tool_loader import get_tools
from agents.research_agent import create_research_agent
from utils.critique_utils import is_critique_node
from utils.debug_utils import state_tracker
from langchain_core.messages import HumanMessage
import asyncio



logger = get_logger(__name__)

llm = create_openai_llm()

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

    state_tracker.update(state)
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

    state_tracker.update(state)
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

    state_tracker.update(state)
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
        structured_llm = llm.with_structured_output(PlannerOutput)
        response = structured_llm.invoke(prompt)
        
        selected = response.selected_subskills[:3]
        if len(selected) < 2:
            raise ValueError("Planner must select at least two subskills")

        state.selected_subskills = selected
    
    except Exception as e:
        state_tracker.capture_error_state()
        raise
    
    state_tracker.update(state)
    # print_planner_results(response.selected_subskills, logger=logger)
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
        parser = OUTPUT_SCHEMA_REGISTRY[metadata["output_schema"]]
        format_instructions = parser.get_format_instructions()
        raw_prompt = build_executor_prompt(state, metadata, format_instructions)
        logger.debug("Executor prompt prepared", extra={"canonical_node": state.cur_canonical_node})

        if metadata.get("requires_tool", False):
            tools = get_tools(metadata["tool_names"])
            research_agent = create_research_agent(llm, tools, max_tool_calls=1)
            
            initial_state = {"messages": [HumanMessage(content=raw_prompt)]}
            final_state = await research_agent.ainvoke(initial_state)
            
            last_msg = final_state["messages"][-1]
            response = parser.parse(last_msg.content)
        else:
            structured_llm = llm.with_structured_output(parser.pydantic_object)
            response = await structured_llm.ainvoke(raw_prompt)

        logger.debug("Skill execution complete", extra={"skill_name": selected_skill.skill_name})
        
        # Convert BaseModel to dict before storing
        if hasattr(response, 'model_dump'):  # Pydantic v2
            serialized_response = response.model_dump()
        elif hasattr(response, 'dict'):  # Pydantic v1
            serialized_response = response.dict()
        else:
            serialized_response = dict(response)

        return serialized_response

    except Exception as e:
        logger.error(
            f"Error executing subskill {selected_skill.skill_name}", 
            extra={"error": str(e)}
        )
        # Return a structured error dict so we don't crash the whole gather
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
        state_tracker.update(state)

    except Exception as e:
        state_tracker.capture_error_state()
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

        if is_critique_node(state.cur_canonical_node):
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
        aggregated_result = llm.invoke(prompt)
        
        canonical_output.aggregate_summary = aggregated_result.content
        setattr(stage_state, state.cur_canonical_node, canonical_output)
        state_tracker.update(state)

    except Exception as e:
        state_tracker.capture_error_state()
        raise
    logger.info(
        "Aggregator finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state
