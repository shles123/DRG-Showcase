from parsers import *
from prompts.build_planner_prompt import build_planner_prompt
from graphs.state_types import MainState
from typing import Callable
from utils import build_prompt_node
from llms.llm import create_openai_llm
from utils import in_memory_handler, load_subskill_metadata
import logging
import json

# logging setup
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
logger.addHandler(in_memory_handler)

llm = create_openai_llm()

crs_supervisor_node = build_prompt_node(
    template_key="crs_supervisor",
    parser_model=CrsSupervisorResponse,
    update_fn=lambda parsed, state: (
        {
          "context": state.crs.context,
          "crs":     state.crs
        }
    ) if parsed.next == "Done" else (
        { 
            "crs": state.crs.copy(update={"crs_supervisor": parsed}),
            "cur_canonical_node": parsed.next
        }
    ),
    next_fn=lambda parsed: "__end__" if parsed.next == "Done" else parsed.next
)


def planner_node(state: MainState) -> Callable:
    # logger.info(f"{template_key} started task")
    print("planner started task")
    cur_canonical_node = state.cur_canonical_node
    prompt = build_planner_prompt(state, cur_canonical_node)
    
    structured_llm = llm.with_structured_output(PlannerResponse)
    response = structured_llm.invoke(prompt)

    # logger.info(f"{template_key} started task")
    print("planner finished task")

    state.selected_subskills = response.selected_subskills
    return state

def execute_skills(state: MainState) -> MainState:
    results = []
    for skill_name in state.selected_subskills:
        
        metadata = load_subskill_metadata(state.skill_name)

        prompt = build_skill_prompt(metadata["prompt_text"], state)
        
        #Build llm function instead
        llm_to_use = llm
        if metadata.get("requires_tool"):
            tool = get_tool(metadata["tool_name"])
            agent = create_react_agent(llm, tools=[tool])
            llm_to_use = agent

        if "output_schema" in metadata:
            llm_to_use = llm_to_use.with_structured_output(metadata["output_schema"])

        response = llm_to_use.invoke({"input": prompt})
        results.append({"skill": skill_name, "output": response})
    
    state.crs.research = results  # or however your output is routed
    return state