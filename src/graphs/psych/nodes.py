from utils import build_prompt_node, build_agent_node
from parsers import *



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