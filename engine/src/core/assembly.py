from typing import Any, List, Dict
from pydantic import BaseModel
from core.formatting import format_agent_state, format_subskill_outputs, format_template_variables
from langchain_core.messages import HumanMessage, SystemMessage
from core.prompt_loader import (
    get_global_system_context,
    load_all_skills_metadata, 
    load_template,
    load_behavior_snippet,
    load_skill,
    load_few_shot_examples,
    load_aggregator_task,
)
from core.constants import (
    EXECUTOR_TEMPLATE_PATH,
    PLANNER_TEMPLATE_PATH,
    AGGREGATOR_TEMPLATE_PATH,
    PLANNER_MIN_SUBSKILLS,
    PLANNER_MAX_SUBSKILLS
)
from core.node_registry import get_required_fields, get_node_tools

def build_node_messages(state: BaseModel, node_type: str, **kwargs) -> List:
    """
    End-to-end assembly of messages for llm query.
    
    Structure:
    1. SystemMessage: Global Context
    2. SystemMessage: Specific Node/Skill Context (Template)
    3. HumanMessage: Dynamic Input + Constraints + Few-Shots
    """
    system_context, user_context = prepare_node_variables(state, node_type, **kwargs)
    
    # Get global system context
    global_context = get_global_system_context()
    
    return [
        SystemMessage(content=global_context),
        SystemMessage(content=system_context),
        HumanMessage(content=user_context)
    ]


def prepare_node_variables(state: BaseModel, node_type: str, **kwargs) -> tuple[str, str]:
    """
    Prepares variables and splits them into System-2 and User-facing context.
    
    Returns:
        (system_specific_content, user_dynamic_content)
    """
    expert = state.cur_expert
    required_fields = get_required_fields(expert)
    
    # Common dynamic state
    accumulated_state = format_agent_state(state, required_fields)
    
    # --- PLANNER NODE ---
    if node_type == "planner":
        # Load Template
        raw_template = load_template(PLANNER_TEMPLATE_PATH)
        
        # System 2 Variables
        available_subskills = load_all_skills_metadata(expert)
        subskills_text = "\n".join([f"- {s['skill_name']}: {s['when_to_use']}" for s in available_subskills])
        
        system_vars = {
            "expert": expert,
            "phase": state.cur_phase,
            "available_subskills": subskills_text,
            "min_subskills": PLANNER_MIN_SUBSKILLS,
            "max_subskills": PLANNER_MAX_SUBSKILLS,
        }
        
        # Formatted System 2 Prompt
        system_content = format_template_variables(raw_template, system_vars)
        
        # User Message Content
        user_content = f"### CURRENT STATE\n{accumulated_state}"
        
        # Add Few-shot
        few_shots = load_few_shot_examples("planner", expert)
        if few_shots:
            user_content += f"\n\n### FEW-SHOT EXAMPLES\n{few_shots}"
            
        return system_content, user_content
        
    # --- AGGREGATOR NODE ---
    elif node_type == "aggregator":
        # Load Template
        raw_template = load_template(AGGREGATOR_TEMPLATE_PATH)
        
        # Load Expert Specific Aggregator Task
        aggregator_task = load_aggregator_task(expert)
        
        # System 2 Variables
        system_vars = {
            "expert": expert,
            "phase": state.cur_phase,
            "aggregator_task": aggregator_task, # NEW VARIABLE
        }
        
        system_content = format_template_variables(raw_template, system_vars)
        
        # User Message Content
        subskill_outputs = kwargs.get("subskill_outputs", [])
        outputs_text = format_subskill_outputs(subskill_outputs)
        
        user_content = f"### SUBSKILL OUTPUTS\n{outputs_text}"
        
        # Add Few-shot
        few_shots = load_few_shot_examples("aggregator", expert)
        if few_shots:
            user_content += f"\n\n### FEW-SHOT EXAMPLES\n{few_shots}"
            
        return system_content, user_content

    # --- EXECUTOR NODE ---
    elif node_type == "executor":
        skill_name = kwargs.get("skill_name")
        if not skill_name:
            raise ValueError("Executor requires 'skill_name' kwarg.")
            
        justification = kwargs.get("justification", "")
        metadata = load_skill(expert, skill_name)    
        
        # Behavior / Constraints Logic
        tool_guidance = ""
        output_constraints = ""
        
        node_tools = get_node_tools(expert)
        if node_tools:
            tool_guidance = load_behavior_snippet("parallel_tool_use")
            output_constraints = load_behavior_snippet("research_constraints")
        else:
            output_constraints = load_behavior_snippet("strict_schema")
            
        # System 2 Content (The Subskill Prompt + Tool Guidance)
        raw_prompt = metadata.get("subskill_prompt", "No prompt content.")
        
        # Load Template
        raw_template = load_template(EXECUTOR_TEMPLATE_PATH)
        
        system_vars = {
            "expert": expert,
            "skill_name": skill_name,
            "justification": justification,
            "subskill_prompt": raw_prompt,
            "tool_guidance": tool_guidance if tool_guidance else ""
        }
        
        system_content = format_template_variables(raw_template, system_vars)
            
        # User Message Content
        user_content = f"### INPUT CONTEXT\n{accumulated_state}\n\n### TASK JUSTIFICATION\n{justification}"
        
        # Add Output Schema Constraints
        if output_constraints:
             user_content += f"\n\n{output_constraints}"
             
        # Add Few-shot
        few_shots = load_few_shot_examples("executor", expert, skill_name)
        if few_shots:
            user_content += f"\n\n### FEW-SHOT EXAMPLES\n{few_shots}"

        return system_content, user_content

    else:
        raise ValueError(f"Unknown node_type: {node_type}")