from utils.prompt_utils import get_canonical_template, load_prompt_string
from utils.state_utils import extract_state_value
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

    prompt_template = load_prompt_string("templates/executor_template.md")
    prompt = prompt_template.format(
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
