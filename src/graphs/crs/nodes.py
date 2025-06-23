from utils import build_prompt_node, build_agent_node
from parsers import *
from tools import tavily_tool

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
            "cur_subgraph": "crs",
            "cur_node": parsed.next
        }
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