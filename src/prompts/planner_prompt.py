from prompts.prompt_utils import get_template_fields, get_planner_prompt, extract_field_value
from prompts.subskill_extractor import load_all_subskill_metadata
from typing import Any
from pydantic import BaseModel

def build_planner_prompt(state: BaseModel, canonical_node: str) -> str:
    template = get_template_fields(canonical_node)
    explanation = template["explanation"]
    stage = state.cur_stage
    subskills = load_all_subskill_metadata(stage, canonical_node)

    
    required_fields = template["required_fields"]
    field_blocks = []
    for field in required_fields:
        value = extract_field_value(state, field)
        field_blocks.append(f"{field.upper()}:\n---------\n{value}\n")

    skill_lines = [f"- {s['skill_name']}: {s['when_to_use']}" for s in subskills]
    skill_listing = "\n".join(skill_lines)

    prompt = get_planner_prompt(canonical_node, stage, explanation, field_blocks, skill_listing)
    return prompt