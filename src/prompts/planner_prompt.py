from utils.prompt_utils import get_canonical_template, load_prompt_string
from utils.state_utils import extract_state_value
from utils.subskill_utils import load_all_subskill_metadata
from typing import Any
from pydantic import BaseModel


def build_planner_prompt(state: BaseModel, canonical_node: str) -> str:
    template = get_canonical_template(canonical_node)
    explanation = template["explanation"]
    available_subskills = load_all_subskill_metadata(state.cur_stage, canonical_node)

    
    required_fields = template["required_fields"]
    field_blocks = []
    for field in required_fields:
        value = extract_state_value(state, field)
        field_blocks.append(f"{field.upper()}:\n---------\n{value}\n")
    
    field_blocks_text = "".join(field_blocks)

    subskill_descriptions = [f"- {s['skill_name']}: {s['when_to_use']}" for s in available_subskills]
    subskills_text = "\n".join(subskill_descriptions)

    prompt_template = load_prompt_string("templates/planner_template.md")
    prompt = prompt_template.format(
        canonical_node=canonical_node,
        stage=state.cur_stage,
        explanation=explanation,
        field_blocks=field_blocks_text,
        subskills_text=subskills_text
    )
    return prompt