from utils.prompt_utils import get_canonical_template, load_prompt_string
from utils.format_utils import format_agent_state
from pydantic import BaseModel

def build_executor_prompt(state: BaseModel, metadata: dict, justification: str) -> str:
    template = get_canonical_template(state.cur_canonical_node)
    explanation = template["explanation"]
    required_fields = template["required_fields"]

    field_blocks_text = format_agent_state(state, required_fields)

    prompt_template = load_prompt_string("templates/executor_template.md")
    # Conditional Tool Guidance & Constraints
    tool_guidance = ""
    output_constraints = ""
    
    if metadata.get("requires_tool", False):
        # Path A: Research (Needs Tools + Reasoning)
        tool_guidance = (
            "5. **Tool Usage:** You MUST batch all search queries into a single parallel tool call in your very first response. "
            "**CRITICAL:** You MUST end your execution by calling the `Submit_Final_Report` tool with your final answer. Do NOT just output text."
        )
        # Research needs CoT to plan searches, so we don't ban it, but we ask for conciseness.
        output_constraints = (
            "### OUTPUT CONSTRAINTS ###\n"
            "1. **CONCISENESS:** Keep your internal reasoning brief and focused on search planning.\n"
            "2. **TOOL FIRST:** Prioritize calling tools over lengthy explanations."
        )
    else:
        # Path B: Standard (Schema Only, No CoT)
        output_constraints = (
            "### OUTPUT CONSTRAINTS ###\n"
            "1. **NO PREAMBLE:** Do not start with 'Here is the result.'\n"
            "2. **NO CHAIN OF THOUGHT:** Do not explain your reasoning process.\n"
            "3. **SCHEMA ADHERENCE:** Your output must strictly follow the required schema.\n"
            "4. **DIRECT EXECUTION:** Output *only* the final JSON object."
        )

    prompt = prompt_template.format(
        stage=state.cur_stage,
        canonical_node=state.cur_canonical_node,
        explanation=explanation,
        field_blocks=field_blocks_text,
        skill_name=metadata["skill_name"],
        Justification=justification,
        prompt_text=metadata["prompt_text"],
        tool_guidance=tool_guidance,
        output_constraints=output_constraints
    )

    return prompt
