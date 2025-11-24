from parsers import *
from prompts.planner_prompt import build_planner_prompt
from graph.state_types import MainState
from typing import Callable
from llms.llm import create_openai_llm
from utils.logging_utils import get_logger
from utils.subskill_utils import load_subskill
from prompts.executor_prompt import build_executor_prompt
from prompts.aggregator_prompt import build_aggregator_prompt
from tools.tool_loader import get_tools
from chains.research_chain import ResearchChain
from utils.critique_utils import is_critique_node
from utils.debug_utils import state_tracker
from utils.print_utils import *


logger = get_logger(__name__)

llm = create_openai_llm()

def global_supervisor_node(state: MainState) -> MainState:
    logger.debug(f"Global supervisor entered. Current stage: {state.cur_stage}")
    print("Global supervisor entered. Current stage:", state.cur_stage)
    
    if state.cur_stage == "crs" and state.crs.status == "done":
        state.cur_stage = "pdms"
    elif state.cur_stage == "pdms" and state.pdms.status == "done":
        state.cur_stage = "rds"
    elif state.cur_stage == "rds" and state.rds.status == "done":
        state.cur_stage = "done"

    logger.debug(f"Global supervisor Finished. Next chosen stage: {state.cur_stage}")
    print("Global supervisor finished. Next chosen stage:", state.cur_stage)
    return state


def crs_supervisor_node(state: MainState) -> MainState:
    logger.debug("CRS supervisor entered.")
    print("CRS supervisor entered.")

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
            print(f"Critique threshold {threshold} passed. Marking CRS done.")
            state.crs.status = "done"
            state.cur_canonical_node = None # update cur_canonical_node when stage is finished
            state.context = state.crs.ctx_synthesis.aggregate_summary
        else:
            print(f"Critique threshold {threshold} too low. Looping back to research.")
            state.cur_canonical_node = "ctx_research"

    else:
        raise ValueError(f"Unexpected CRS step: {state.cur_canonical_node}")

    state_tracker.update(state)
    logger.debug("CRS supervisor exiting. Next step: %s", state.cur_canonical_node)
    print("CRS supervisor exiting. Next step:", state.cur_canonical_node)
    return state


def pdms_supervisor_node(state: MainState) -> MainState:
    logger.debug("PDMS supervisor entered.")
    print("PDMS supervisor entered.")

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
            print(f"Critique threshold {threshold} passed. Marking PDMS done.")
            state.pdms.status = "done"
            state.cur_canonical_node = None # update cur_canonical_node to None when stage is finished
            state.psy_analysis = state.pdms.psy_classifier.aggregate_summary
            state.psy_nudge = state.pdms.psy_nudge.aggregate_summary
        else:
            print(f"Critique threshold {threshold} too low. Looping back to psy_classifier.")
            state.cur_canonical_node = "psy_classifier"

    else:
        raise ValueError(f"Unexpected PDMS step: {state.cur_canonical_node}")

    state_tracker.update(state)
    logger.debug("PDMS supervisor exiting. Next step: %s", state.cur_canonical_node)
    print("PDMS supervisor exiting. Next step:", state.cur_canonical_node)
    return state

def rds_supervisor_node(state: MainState) -> MainState:
    logger.debug("RDS supervisor entered.")
    print("RDS supervisor entered.")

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
            print(f"Critique threshold {threshold} passed. Marking RDS done.")
            state.rds.status = "done"
            state.response = state.rds.draft_finalizer.aggregate_summary
        else:
            print(f"Critique threshold {threshold} too low. Looping back to draft_generator.")
            state.cur_canonical_node = "draft_generator"

    else:
        raise ValueError(f"Unexpected RDMS step: {state.cur_canonical_node}")

    state_tracker.update(state)
    logger.debug("RDS supervisor exiting. Next step: %s", state.cur_canonical_node)
    print("RDS supervisor exiting. Next step:", state.cur_canonical_node)
    return state

def planner_node(state: MainState) -> Callable:
    logger.debug("planner started task")
    print(f"planner started task for {state.cur_canonical_node}")

    try:
        cur_canonical_node = state.cur_canonical_node
        prompt = build_planner_prompt(state, cur_canonical_node)
        print(f"Raw prompt for {state.cur_canonical_node}: {prompt}")
        structured_llm = llm.with_structured_output(PlannerOutput)
        response = structured_llm.invoke(prompt)
        
        state.selected_subskills = response.selected_subskills
    
    except Exception as e:
        state_tracker.capture_error_state()
        raise
    
    state_tracker.update(state)
    print_planner_results(response.selected_subskills)
    logger.debug("planner finished task")
    print(f"planner finished task for {state.cur_canonical_node}")
    return state

def execute_skills_node(state: MainState) -> MainState:
    logger.debug(f"executor started task for {state.cur_canonical_node}")
    print(f"executor started task for {state.cur_canonical_node}")
    
    try:
        results = []
        for i, selected_skill in enumerate(state.selected_subskills):
            print(f"\nProcessing skill {i+1}: {selected_skill.skill_name}")
            
            metadata = load_subskill(state.cur_stage, state.cur_canonical_node, selected_skill.skill_name)
            parser = OUTPUT_SCHEMA_REGISTRY[metadata["output_schema"]]
            format_instructions = parser.get_format_instructions()
            raw_prompt = build_executor_prompt(state, metadata, format_instructions)
            print(f"Raw prompt for {state.cur_canonical_node}: {raw_prompt}")
            if metadata.get("requires_tool", False):
                tools = get_tools(metadata["tool_names"])
                research_chain = ResearchChain(llm, tools)
                response = research_chain.execute(raw_prompt, parser)
            else:
                structured_llm = llm.with_structured_output(parser.pydantic_object)
                response = structured_llm.invoke(raw_prompt)

            logger.debug(f"✅ Skill complete: {response}")
            
            # Convert BaseModel to dict before storing
            if hasattr(response, 'model_dump'):  # Pydantic v2
                serialized_response = response.model_dump()
            elif hasattr(response, 'dict'):  # Pydantic v1
                serialized_response = response.dict()
            else:
                serialized_response = dict(response)

            print_skill_completion(serialized_response, state.cur_canonical_node)
            results.append(serialized_response)

        print(f"\n{'='*60}")
        print(f"🎯 SUBSKILL RESULTS FOR: {state.cur_canonical_node.upper()}")
        print(f"{'='*60}")
        print(results)
        print(f"{'='*60}\n")

        output = CanonicalNodeOutput(subskill_outputs=results)
        stage = state.cur_stage
        substate = getattr(state, stage)
        setattr(substate, state.cur_canonical_node, output)
        state_tracker.update(state)
    
    except Exception as e:
        state_tracker.capture_error_state()
        raise

    print(f"executor finished task for {state.cur_canonical_node}")
    return state

def aggregator_node(state: MainState) -> MainState:
    print(f"Aggregator node entered for {state.cur_canonical_node}")
    
    try:
        stage_state = getattr(state, state.cur_stage)
        canonical_output = getattr(stage_state, state.cur_canonical_node)

        if is_critique_node(state.cur_canonical_node):
            individual_thresholds = []
            print("🔍 Extracting individual thresholds:")
            
            for output in canonical_output.subskill_outputs:
                if 'threshold' in output:
                    individual_thresholds.append(output['threshold'])
                    skill_name = output.get('skill_name', 'Unknown')
                    print(f"   📊 {skill_name}: {output['threshold']}")
                else:
                    skill_name = output.get('skill_name', 'Unknown')
                    print(f"   ⚠️ {skill_name}: NO THRESHOLD FOUND")
            
            if individual_thresholds:
                avg_threshold = sum(individual_thresholds) / len(individual_thresholds)
                canonical_output.threshold = avg_threshold
                print(f"✅ Calculated average threshold: {avg_threshold}")
            else:
                print("❌ ERROR: No individual thresholds found!")
                canonical_output.threshold = 0.0
        
        prompt = build_aggregator_prompt(state, canonical_output.subskill_outputs)
        print(f"Raw prompt for {state.cur_canonical_node}: {prompt}")
        aggregated_result = llm.invoke(prompt)
        
        canonical_output.aggregate_summary = aggregated_result.content
        setattr(stage_state, state.cur_canonical_node, canonical_output)
        state_tracker.update(state)
        print_aggregation_details(state.cur_canonical_node, canonical_output.subskill_outputs, aggregated_result)

    except Exception as e:
        state_tracker.capture_error_state()
        raise
    print(f"Aggregator finished task for {state.cur_canonical_node}")
    return state