from prompts.planner_template import get_template_and_fields
from utils.subskill_extractor import load_subskill_metadata
from typing import Any
from pydantic import BaseModel

def extract_field_value(state: BaseModel, field_name: str) -> Any:
    if hasattr(state, field_name):
        return getattr(state, field_name)
    
    for substate in ["crs", "pdms", "rds"]:
        if hasattr(state, substate):
            sub = getattr(state, substate)
            if hasattr(sub, field_name):
                return getattr(sub, field_name)
    return f"[Missing: {field_name}]"

def build_planner_prompt(state: BaseModel, canonical_node: str) -> str:
    template = get_template_and_fields(canonical_node)
    explanation = template["explanation"]
    subgraph = template["subgraph"]
    subskills = load_subskill_metadata(template["subgraph"], canonical_node)

    
    required_fields = template["required_fields"]
    field_blocks = []
    for field in required_fields:
        value = extract_field_value(state, field)
        field_blocks.append(f"{field.upper()}:\n---------\n{value}\n")

    skill_lines = [f"- {s['skill_name']}: {s['when_to_use']}" for s in subskills]
    skill_listing = "\n".join(skill_lines)

    prompt = f"""You are the planning agent for the canonical node `{canonical_node}` within the `{subgraph}` subgraph.

Canonical Node Purpose:
-------------
{explanation}

EXTRACTED INFORMATION:
---------------------
Below is current generated information from the life cycle of the agent. Use this information to plan the next steps.

{"".join(field_blocks)}

AVAILABLE SUBSKILLS:
--------------------
choose from the following subskills to plan the next steps. 
Each subskill has a skill_name and a description of when_to_use it (format - <skill_name>: <when_to_use>).
{skill_listing}

Return a list of subskills to apply in this order. Format:
["skill_1", "skill_2", ...]
"""
    
    return prompt