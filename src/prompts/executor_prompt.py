from utils.prompt_utils import get_canonical_template
from utils.state_utils import extract_state_value
from prompts.prompt_templates import EXECUTOR_PROMPT_TEMPLATE
from typing import Any
from pydantic import BaseModel

def build_executor_prompt(state: BaseModel, metadata: dict, format_instructions: str) -> str:
    template = get_canonical_template(state.cur_canonical_node)
    explanation = template["explanation"]
    required_fields = template["required_fields"]

    field_blocks = []
    for field in required_fields:
        value = extract_state_value(state, field)
        field_blocks.append(f"{field.upper()}:\n---------\n{value}\n")
    
    field_blocks_text = "".join(field_blocks)

    prompt = EXECUTOR_PROMPT_TEMPLATE.format(
        canonical_node=state.cur_canonical_node,
        stage=state.cur_stage,
        explanation=explanation,
        field_blocks=field_blocks_text,
        skill_name=metadata["skill_name"],
        when_to_use=metadata["when_to_use"],
        prompt_text=metadata["prompt_text"],
        format_instructions=format_instructions
    )

    return prompt
