from prompts.prompt_utils import get_template_fields, extract_field_value, get_executor_prompt
from typing import Any
from pydantic import BaseModel

def build_executor_prompt(state: BaseModel, metadata: dict) -> str:
    template = get_template_fields(state.cur_canonical_node)
    explanation = template["explanation"]
    stage = state.cur_stage

    required_fields = template["required_fields"]
    field_blocks = []
    for field in required_fields:
        value = extract_field_value(state, field)
        field_blocks.append(f"{field.upper()}:\n---------\n{value}\n")

    prompt = get_executor_prompt(state.cur_canonical_node, stage, explanation, field_blocks, metadata["skill_name"], metadata["when_to_use"], metadata["prompt_text"])

    return prompt
