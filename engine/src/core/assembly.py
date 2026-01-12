from typing import Any, List, Dict
from pydantic import BaseModel
from core.formatting import format_agent_state, format_subskill_outputs, format_template_variables
from langchain_core.messages import HumanMessage, SystemMessage
from core.prompt_loader import (
    get_global_system_context,
    load_all_subskill_metadata, 
    load_template,
    load_behavior_snippet,
    load_subskill,
    load_few_shot_examples,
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
    
    Args:
        state: The current graph state.
        node_type: 'planner', 'executor', or 'aggregator'.
        **kwargs: Additional context needed for specific nodes 
                  (e.g., 'subskill_metadata' for executor, 'subskill_outputs' for aggregator).
                  
    Returns:
        List of LangChain messages (System + Human).
    """
    variables = prepare_node_variables(state, node_type, **kwargs)
    
    template_map = {
        "planner": PLANNER_TEMPLATE_PATH,
        "executor": EXECUTOR_TEMPLATE_PATH,
        "aggregator": AGGREGATOR_TEMPLATE_PATH
    }
    
    # Load and format template
    template_path = template_map.get(node_type)
    raw_template = load_template(template_path)
    formatted_content = format_template_variables(raw_template, variables)
    
    # Get global system context
    global_context = get_global_system_context()
    
    # Construct messages identically for all node types
    return [
        SystemMessage(content=global_context),
        HumanMessage(content=formatted_content)
    ]


def _add_few_shot_header(examples: str) -> str:
    if examples and examples.strip():
        # Check if it's a placeholder
        if "no" in examples.lower() and "few shots" in examples.lower():
             return ""
        return f"### FEW-SHOT EXAMPLES\n{examples}"
    return ""

def prepare_node_variables(state: BaseModel, node_type: str, **kwargs) -> Dict[str, Any]:
    """
    This function prepares all variables needed for prompt interpolation.
    
    Args:
        state: The current graph state.
        node_type: 'planner', 'executor', or 'aggregator'.
        **kwargs: Node-specific additional context.
        
    Returns:
        Dictionary of variables ready for template formatting.
    """
    
    expert = state.cur_expert
    required_fields = get_required_fields(expert)
    
    variables = {
        "expert": expert,
        "phase": state.cur_phase,
        "accumulated_state": format_agent_state(state, required_fields)
    }

    # --- PLANNER NODE ---
    if node_type == "planner":
        available_subskills = load_all_subskill_metadata(state.cur_phase, expert)
        
        variables.update({
            "available_subskills": "\n".join([f"- {s['skill_name']}: {s['when_to_use']}" for s in available_subskills]),
            "min_subskills": PLANNER_MIN_SUBSKILLS,
            "max_subskills": PLANNER_MAX_SUBSKILLS,
            "examples": _add_few_shot_header(load_few_shot_examples("planner", expert))
        })
        
    # --- AGGREGATOR NODE ---
    elif node_type == "aggregator":
        subskill_outputs = kwargs.get("subskill_outputs", [])
        
        variables.update({
            "subskill_outputs_text": format_subskill_outputs(subskill_outputs),
            "examples": _add_few_shot_header(load_few_shot_examples("aggregator", expert))
        })

    # --- EXECUTOR NODE ---
    elif node_type == "executor":
        skill_name = kwargs.get("skill_name")
        if not skill_name:
            raise ValueError("Executor requires 'skill_name' kwarg.")
            
        justification = kwargs.get("justification", "")

        metadata = load_subskill(state.cur_phase, expert, skill_name)    
        
        # Tool Guidance / Constraints Logic
        tool_guidance = ""
        output_constraints = ""
        
        # Check if canonical node has tools enabled
        node_tools = get_node_tools(expert)

        if node_tools:
            tool_guidance = load_behavior_snippet("parallel_tool_use")
            output_constraints = load_behavior_snippet("research_constraints")
        else:
            output_constraints = load_behavior_snippet("strict_schema")
            
        # Combine prompt elements
        raw_prompt = metadata.get("subskill_prompt", "No prompt content.")
        if tool_guidance:
            final_subskill_prompt = f"{raw_prompt}\n\n{tool_guidance}"
        else:
            final_subskill_prompt = raw_prompt
            
        variables.update({
            "skill_name": skill_name,
            "justification": justification,
            "subskill_prompt": final_subskill_prompt,
            "output_constraints": output_constraints,
            "examples": _add_few_shot_header(load_few_shot_examples("executor", expert)) # Load per-expert examples
        })

    else:
        raise ValueError(f"Unknown node_type: {node_type}")

    return variables