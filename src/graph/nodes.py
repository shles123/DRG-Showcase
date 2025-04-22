from tools import tavily_tool
from llms.llm import create_openai_llm
from utils import in_memory_handler, build_prompt_node, build_agent_node
import logging
from parsers import *
from .types import MainState

# logging setup
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
logger.addHandler(in_memory_handler)

# llm import
llm = create_openai_llm()

############### Context and its Subgraph #################
##########################################################

def context_node(state: MainState) -> MainState:
    return state

crs_supervisor_node = build_prompt_node(
    template_key="crs_supervisor",
    parser_model=crs_supervisor_response,
    extract_args=lambda state: {
        "input_text": state.input_text,
        "current_context": state.crs.context or "No context done yet",
        "critique": state.crs.critique_context or "No critique done yet",
        "research": state.crs.research or "No research done yet",
    },
    update_fn=lambda parsed, state: (
        {
          "context": state.crs.context,
          "crs":     state.crs
        }
    ) if parsed.next == "Done" else (
        { "crs": state.crs.copy(update={ "crs_supervisor": parsed }) }
    ),
    next_fn=lambda parsed: "__end__" if parsed.next == "Done" else parsed.next
)

research_node = build_agent_node(
    template_key="research",
    parser_model=research_response,
    extract_args=lambda state: {
        "input_text":   state.input_text,
        "current_context": state.crs.context or "No context done yet",
        "past_research": state.crs.research or "No previous research",
        "tools": "tavily_tool",
        "tool_names": [tavily_tool.name]
    },
    tools=[tavily_tool],
    update_fn=lambda parsed, state: {
        "crs": state.crs.copy(update={ "research": parsed })
    },
    next_fn=lambda _: "crs_supervisor_node",
)

synthesize_node = build_prompt_node(
    template_key="synthesize",
    parser_model=synthesize_response,
    extract_args=lambda state: {
        "input_text":   state.input_text,
        "past_research": state.crs.research or "No previous research",
    },
    update_fn=lambda parsed, state: {
        "crs": state.crs.copy(update={"context": parsed})
    },
    next_fn=lambda _: "critique_context_node"
)

critique_context_node = build_prompt_node(
    template_key="critique_context",
    parser_model=critique_context_response,
    extract_args=lambda state: {
        "input_text": state.input_text,
        "current_context": state.crs.context or "No context done yet",
    },
    update_fn=lambda parsed, state: {
        "crs": state.crs.copy(update={"critique_context": parsed})
    }, 
    next_fn=lambda _: "crs_supervisor_node"
)

############### Psych Mapping and its Subgraph ################
###############################################################

def psych_dev_node(state: MainState) -> MainState:
    return state

pdms_supervisor_node = build_prompt_node(
    template_key="pdms_supervisor",
    parser_model=pdms_supervisor_response,
    extract_args=lambda state: {
        "input_text": state.input_text,
        "context": state.context,
        "stage_classification": state.pdms.stage_classifier or "No stage classifier done yet",
        "nudge_recommendation": state.pdms.nudge_recommendation or "No nudge recommendation done yet",
        "critique_psych": state.pdms.critique_psych or "No critique done yet",
        "input_text": state.input_text
    },
    update_fn=lambda parsed, state: (
        {
          "psych_stage": state.pdms.stage_classifier,
          "pdms":     state.pdms
        }
    ) if parsed.next == "Done" else (
        { "pdms": state.pdms.copy(update={ "pdms_supervisor": parsed }) }
    ),
    next_fn=lambda parsed: "__end__" if parsed.next == "Done" else parsed.next
)

stage_classifier_node = build_prompt_node(
    template_key="stage_classifier",
    parser_model=stage_classifier_response,
    extract_args=lambda state: {
        "context": state.context or  "No context done yet",
        "input_text": state.input_text
    },
    update_fn=lambda parsed, state: {
        "pdms": state.pdms.copy(update={"stage_classifier": parsed})
    },
    next_fn=lambda _: "nudge_recommendation_node" 
)

nudge_recommendation_node = build_prompt_node(
    template_key="nudge_recommendation",
    parser_model=nudge_recommendation_response,
    extract_args=lambda state: {
        "input_text": state.input_text,
        "context": state.context or  "No context done yet",
        "psych_stage": state.pdms.stage_classifier or "No stage classifier done yet"
    },
    update_fn=lambda parsed, state: {
        "pdms": state.pdms.copy(update={"nudge_recommendation": parsed})
    },
    next_fn=lambda _: "critique_psych_node"
)

critique_psych_node = build_prompt_node(
    template_key="critique_psych",
    parser_model=critique_psych_dev_response,
    extract_args=lambda state: {
        "input_text": state.input_text,
        "context": state.context,
        "psych_stage": state.pdms.stage_classifier or "No stage classifier done yet",
        "nudge_recommendation": state.pdms.nudge_recommendation or "No nudge recommendation done yet"
    },
    update_fn=lambda parsed, state: {
        "pdms": state.pdms.copy(update={"critique_psych": parsed})
    },
    next_fn=lambda _: "pdms_supervisor_node"
)

################## Response and its Subgraph ##################
###############################################################

def response_node(state: MainState) -> MainState:
    return state

rds_supervisor_node = build_prompt_node(
    template_key="rds_supervisor",
    parser_model=rds_supervisor_response,
    extract_args=lambda state: {
        "draft_generation": state.rds.draft_generation or "No draft generation done yet",
        "draft_critique": state.rds.draft_critique or "No draft critique done yet"
    },
    update_fn=lambda parsed, state: (
        {
          "response": state.rds.draft_generation,
          "rds":     state.rds
        }
    ) if parsed.next == "Done" else (
        { "rds": state.rds.copy(update={ "rds_supervisor": parsed }) }
    ),
    next_fn=lambda parsed: "__end__" if parsed.next == "Done" else parsed.next
)

draft_generator_node = build_prompt_node(
    template_key="draft_generator",
    parser_model=draft_generator_response,
    extract_args=lambda state: {
        "input_text": state.input_text,
        "context": state.context,
        "psych_stage": state.psych_stage,
        "nudge_recommendation": state.pdms.nudge_recommendation,
        "draft_generation": state.rds.draft_generation or "No draft generation done yet",
        "draft_critique": state.rds.draft_critique or "No draft critique done yet"
    },
    update_fn=lambda parsed, state: {
        "rds": state.rds.copy(update={"draft_generation": parsed})
    },
    next_fn=lambda _: "critique_draft_node"
)

critique_draft_node = build_prompt_node(
    template_key="critique_draft",
    parser_model=critique_draft_response,
    extract_args=lambda state: {
        "input_text": state.input_text,
        "context": state.context,
        "psych_stage": state.psych_stage,
        "nudge_recommendation": state.pdms.nudge_recommendation,
        "draft_generation": state.rds.draft_generation or "No draft generation done yet",
        "draft_critique": state.rds.draft_critique or "No draft critique done yet"
    },
    update_fn=lambda parsed, state: {
        "rds": state.rds.copy(update={"draft_critique": parsed})
    },
    next_fn=lambda _: "rds_supervisor_node"
)