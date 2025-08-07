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
from utils.critique_utils import is_critique_node, handle_critique_completion
from utils.print_utils import *


logger = get_logger(__name__)

llm = create_openai_llm()

def global_supervisor_node(state: MainState) -> MainState:
    logger.debug(f"Global supervisor entered. Current stage: {state.cur_stage}")
    print("Global supervisor entered. Current stage:", state.cur_stage)
    
    if state.cur_stage == "crs" and state.crs.status == "done":
        state.context = state.crs.synthesize.summary
        print(f"Updated context with synthesis summary:\n\n{state.context}")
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
        state.cur_canonical_node = "ctx_researcher"
        state.crs.status = "in_progress"
        return state

    if state.cur_canonical_node == "ctx_researcher":
        state.cur_canonical_node = "ctx_synthesizer"

    elif state.cur_canonical_node == "ctx_synthesizer":
        state.cur_canonical_node = "ctx_critique"

    elif state.cur_canonical_node == "ctx_critique":

        threshold = state.crs.critique_context.threshold or 0.0
        if threshold >= 0.65:
            print(f"Critique threshold {threshold} passed. Marking CRS done.")
            state.crs.status = "done"
        else:
            print(f"Critique threshold {threshold} too low. Looping back to research.")
            state.cur_canonical_node = "ctx_researcher"

    else:
        raise ValueError(f"Unexpected CRS step: {state.cur_canonical_node}")

    logger.debug("CRS supervisor exiting. Next step: %s", state.cur_canonical_node)
    print("CRS supervisor exiting. Next step:", state.cur_canonical_node)
    return state


def planner_node(state: MainState) -> Callable:
    logger.debug("planner started task")
    print(f"planner started task for {state.cur_canonical_node}")

    cur_canonical_node = state.cur_canonical_node
    prompt = build_planner_prompt(state, cur_canonical_node)
    
    structured_llm = llm.with_structured_output(PlannerOutput)
    response = structured_llm.invoke(prompt)
    
    state.selected_subskills = response.selected_subskills

    print_planner_results(response.selected_subskills)
    logger.debug("planner finished task")
    print(f"planner finished task for {state.cur_canonical_node}")
    return state

def execute_skills_node(state: MainState) -> MainState:
    logger.debug(f"executor started task for {state.cur_canonical_node}")
    print(f"executor started task for {state.cur_canonical_node}")
    results = []
    
    for i, selected_skill in enumerate(state.selected_subskills):
        print(f"\nProcessing skill {i+1}: {selected_skill.skill_name}")
        
        metadata = load_subskill(state.cur_stage, state.cur_canonical_node, selected_skill.skill_name)
        parser = OUTPUT_SCHEMA_REGISTRY[metadata["output_schema"]]
        format_instructions = parser.get_format_instructions()
        raw_prompt = build_executor_prompt(state, metadata, format_instructions)
        
        if metadata.get("requires_tool", False):
            tools = get_tools(metadata["tool_names"])
            research_chain = ResearchChain(llm, tools)
            response = research_chain.execute(raw_prompt, parser)
        else:
            structured_llm = llm.with_structured_output(parser.pydantic_object)
            response = structured_llm.invoke(raw_prompt)
        
        print_skill_completion(response, state.cur_canonical_node)
        logger.debug(f"✅ Skill complete: {response}")
        results.append(response)
    
    output = CanonicalNodeOutput(outputs=results, summary=None)
    stage = state.cur_stage
    substate = getattr(state, stage)
    setattr(substate, state.cur_canonical_node, output)
    
    print(f"executor finished task for {state.cur_canonical_node}")
    return state

def aggregator_node(state: MainState) -> MainState:
    print(f"Aggregator node entered for {state.cur_canonical_node}")
    
    stage_state = getattr(state, state.cur_stage)
    canonical_output = getattr(stage_state, state.cur_canonical_node)

    prompt = build_aggregator_prompt(state, canonical_output.outputs)
    aggregated_result = llm.invoke(prompt)
    
    canonical_output.aggregate_output = aggregated_result
    setattr(stage_state, state.cur_canonical_node, canonical_output)

    print_aggregation_details(state.cur_canonical_node, canonical_output.outputs, aggregated_result)

    if is_critique_node(state.cur_canonical_node):
        handle_critique_completion(state)

        threshold = getattr(canonical_output, 'threshold', None)
        threshold_passed = getattr(canonical_output, 'threshold_passed', None)
        print_critique_completion(state.cur_canonical_node, threshold, threshold_passed)

    print(f"Aggregator finished task for {state.cur_canonical_node}")
    return state