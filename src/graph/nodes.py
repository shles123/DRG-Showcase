from parsers import *
from prompts.planner_prompt import build_planner_prompt
from graph.state_types import MainState
from typing import Callable, List
from llms.llm import create_openai_llm
from utils.logger import get_logger
from prompts.subskill_extractor import load_subskill
from prompts.executor_prompt import build_executor_prompt
from tools.tool_loader import get_tools
from langchain.prompts import PromptTemplate
from langchain_core.runnables import RunnableSequence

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
        state.cur_canonical_node = "research"
        state.crs.status = "in_progress"
        return state

    if state.cur_canonical_node == "research":
        state.cur_canonical_node = "synthesize"

    elif state.cur_canonical_node == "synthesize":
        state.cur_canonical_node = "critique_context"

    elif state.cur_canonical_node == "critique_context":
        
        threshold = state.crs.critique_context.threshold or 0.0
        if threshold >= 0.65:
            print(f"Critique threshold {threshold} passed. Marking CRS done.")
            state.crs.status = "done"
        else:
            print(f"Critique threshold {threshold} too low. Looping back to research.")
            state.cur_canonical_node = "research"

    else:
        raise ValueError(f"Unexpected CRS step: {state.cur_canonical_node}")

    logger.debug("CRS supervisor exiting. Next step: %s", state.cur_canonical_node)
    print("CRS supervisor exiting. Next step:", state.cur_canonical_node)
    return state


def planner_node(state: MainState) -> Callable:
    # logger.debug(planner started task")
    print("planner started task")
    cur_canonical_node = state.cur_canonical_node
    prompt = build_planner_prompt(state, cur_canonical_node)
    
    structured_llm = llm.with_structured_output(PlannerOutput)
    response = structured_llm.invoke(prompt)

    # logger.debug(planner finished task")
    state.selected_subskills = response.selected_subskills
    print("planner finished task")
    return state


def execute_skills_node(state: MainState) -> MainState:
    """
    Executes the selected skills for the current stage and canonical node.
    """
    print("executor started task")
    results = []
    for selected_skill in state.selected_subskills:
        metadata = load_subskill(state.cur_stage, state.cur_canonical_node, selected_skill.skill_name)
        raw_prompt = build_executor_prompt(state, metadata)
        prompt = PromptTemplate.from_template(raw_prompt)
        
        llm_to_use = llm
        if metadata.get("requires_tool", False):
            tools = get_tools(metadata["tool_names"])
            llm_to_use = llm.bind_tools(tools).with_config({"tool_choice": "auto"}) 
        
        parser = OUTPUT_SCHEMA_REGISTRY[metadata["output_schema"]]

        chain: RunnableSequence = prompt | llm_to_use | parser
        response = chain.invoke({"input": raw_prompt})
        results.append(response)
    
    output = CanonicalNodeOutput(
        outputs=results,
        summary=None
    )
    stage = state.cur_stage
    substate = getattr(state, stage)
    
    setattr(substate, state.cur_canonical_node, output)
    print("executor finished task")
    return state