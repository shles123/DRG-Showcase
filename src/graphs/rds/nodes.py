from utils import build_prompt_node
from parsers import *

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