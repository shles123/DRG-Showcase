from pydantic import BaseModel
from typing import Any



CANONICAL_PLANNER_TEMPLATES = {
    "research": {
        "explanation": "Research on a given topic",
        "required_fields": ["input_text", "current_context", "past_research",],
    },
}


def get_template_fields(canonical_name: str):
    try:
        return CANONICAL_PLANNER_TEMPLATES[canonical_name]
    except KeyError:
        raise ValueError(f"No planner prompt template found for canonical node: {canonical_name}")


def extract_field_value(state: BaseModel, field_name: str) -> Any:
    if hasattr(state, field_name):
        return getattr(state, field_name)
    
    for substate in ["crs", "pdms", "rds"]:
        if hasattr(state, substate):
            sub = getattr(state, substate)
            if hasattr(sub, field_name):
                return getattr(sub, field_name)
    return f"[Missing: {field_name}]"



def get_planner_prompt(canonical_node: str, stage: str, explanation: str, field_blocks: list, skill_listing: str):
    return f"""You are the planning agent for the canonical node `{canonical_node}` within the `{stage}` stage.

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
    
def get_executor_prompt(canonical_node: str, stage: str, explanation: str, field_blocks: list, skill_name: str, when_to_use: str, prompt_text: str):
    return f"""You are the Executor agent for the canonical node `{canonical_node}` within the `{stage}` stage.

CANONICAL NODE PURPOSE:
-------------
{explanation}

EXTRACTED INFORMATION:
---------------------
Below is current information generated during the agent’s lifecycle. Use it to perform the subskill task:

{"".join(field_blocks)}

Subskill to Execute
- **Skill Name**: {skill_name}  
- **When to Use**: {when_to_use}

SUBSKILL PROMPT
--------------
Now, perform the following subskill based on the EXTRACTED INFORMATION and prompt.

{prompt_text}
"""