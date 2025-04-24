from tools import tavily_tool
from utils import build_prompt_node, build_agent_node
from parsers import *
from .types import MainState

############### Context and its Subgraph #################
##########################################################

def context_node(state: MainState) -> MainState:
    return state

crs_supervisor_node = build_prompt_node(
    template_key="crs_supervisor",
    parser_model=CrsSupervisorResponse,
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
    parser_model=ResearchResponse,
    tools=[tavily_tool],
    update_fn=lambda parsed, state: {
        "crs": state.crs.copy(update={ "research": parsed })
    },
    next_fn=lambda _: "crs_supervisor_node",
)

synthesize_node = build_prompt_node(
    template_key="synthesize",
    parser_model=SynthesizeResponse,
    update_fn=lambda parsed, state: {
        "crs": state.crs.copy(update={"context": parsed})
    },
    next_fn=lambda _: "critique_context_node"
)

critique_context_node = build_prompt_node(
    template_key="critique_context",
    parser_model=CritiqueContextResponse,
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
    parser_model=PdmsSupervisorResponse,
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
    parser_model=StageClassifierResponse,
    update_fn=lambda parsed, state: {
        "pdms": state.pdms.copy(update={"stage_classifier": parsed})
    },
    next_fn=lambda _: "nudge_recommendation_node" 
)

nudge_recommendation_node = build_prompt_node(
    template_key="nudge_recommendation",
    parser_model=NudgeRecommendationResponse,
    update_fn=lambda parsed, state: {
        "pdms": state.pdms.copy(update={"nudge_recommendation": parsed})
    },
    next_fn=lambda _: "critique_psych_node"
)

critique_psych_node = build_prompt_node(
    template_key="critique_psych",
    parser_model=CritiquePsychDevResponse,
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
    parser_model=RdsSupervisorResponse,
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
    parser_model=DraftGeneratorResponse,
    update_fn=lambda parsed, state: {
        "rds": state.rds.copy(update={"draft_generation": parsed})
    },
    next_fn=lambda _: "critique_draft_node"
)

critique_draft_node = build_prompt_node(
    template_key="critique_draft",
    parser_model=CritiqueDraftResponse,
    update_fn=lambda parsed, state: {
        "rds": state.rds.copy(update={"draft_critique": parsed})
    },
    next_fn=lambda _: "rds_supervisor_node"
)