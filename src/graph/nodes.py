from parsers import *
from prompts.planner_prompt import build_planner_prompt
from graph.state_types import MainState
from typing import Callable
from llms.llm import create_openai_llm
from utils.logger import get_logger
from utils.subskill_extractor import load_subskill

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
    # logger.info(f"{template_key} started task")
    print("planner started task")
    cur_canonical_node = state.cur_canonical_node
    prompt = build_planner_prompt(state, cur_canonical_node)
    
    structured_llm = llm.with_structured_output(PlannerOutput)
    response = structured_llm.invoke(prompt)

    # logger.info(f"{template_key} started task")
    print("planner finished task")

    state.selected_subskills = response.selected_subskills
    return state


def execute_skills(state: MainState) -> MainState:
    results = []
    for skill_name in state.selected_subskills:
        
        metadata = load_subskill(skill_name)
        prompt = build_skill_prompt(metadata["prompt_text"], state)
        
        if metadata.get("requires_tool"):
            tool = get_tool(metadata["tool_name"])
            agent = create_react_agent(llm, tools=[tool])
            llm_to_use = agent

        
        llm_to_use = llm.with_structured_output(metadata["output_schema"])

        response = llm_to_use.invoke({"input": prompt})
        results.append({"skill": skill_name, "output": response})
    
    state.crs.research = results  # or however your output is routed
    return state