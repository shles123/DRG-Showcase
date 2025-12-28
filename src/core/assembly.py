from typing import Any, List, Dict
from pydantic import BaseModel
from core.formatting import format_agent_state, format_subskill_outputs
from langchain_core.messages import HumanMessage, SystemMessage
from core.prompt_loader import (
    get_global_system_context,
    get_canonical_template, 
    load_all_subskill_metadata, 
    load_split_prompt,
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

    template_path = template_map.get(node_type)

    global_context = get_global_system_context()
    sys_instruction, task_content = load_split_prompt(template_path, variables)
    
    return [
        SystemMessage(content=global_context),
        HumanMessage(content=f"### INSTRUCTIONS ###\n{sys_instruction}\n\n### TASK CONTEXT ###\n{task_content}")
    ]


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
    
    canonical_node = state.cur_canonical_node
    
    # Common variables across all node types
    required_fields = get_required_fields(canonical_node)
    template = get_canonical_template(canonical_node)
    
    variables = {
        "canonical_node": canonical_node,
        "stage": state.cur_stage,
        "accumulated_state": format_agent_state(state, required_fields),
        "explanation": template["explanation"]
    }

    # --- PLANNER NODE ---
    if node_type == "planner":
        available_subskills = load_all_subskill_metadata(state.cur_stage, canonical_node)
        
        variables.update({
            "available_subskills": "\n".join([f"- {s['skill_name']}: {s['when_to_use']}" for s in available_subskills]),
            "min_subskills": PLANNER_MIN_SUBSKILLS,
            "max_subskills": PLANNER_MAX_SUBSKILLS,
            "examples": load_few_shot_examples("planner_logic", canonical_node)
        })
        
    # --- AGGREGATOR NODE ---
    elif node_type == "aggregator":
        subskill_outputs = kwargs.get("subskill_outputs", [])
        
        variables.update({
            "aggregator_task": template.get("aggregator_task", f"Aggregate outputs for {canonical_node}"),
            "aggregator_output_instruction": template.get("aggregator_output", "Provide a comprehensive summary."),
            "subskill_outputs_text": format_subskill_outputs(subskill_outputs),
            "examples": load_few_shot_examples("aggregator", canonical_node)
        })

    # --- EXECUTOR NODE ---
    elif node_type == "executor":
        skill_name = kwargs.get("skill_name")
        if not skill_name:
            raise ValueError("Executor requires 'skill_name' kwarg.")
            
        justification = kwargs.get("justification", "")

        metadata = load_subskill(state.cur_stage, canonical_node, skill_name)    
        
        # Tool Guidance / Constraints Logic
        tool_guidance = ""
        output_constraints = ""
        
        # Check if canonical node has tools enabled
        node_tools = get_node_tools(canonical_node)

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
            "examples": load_few_shot_examples("executor", canonical_node) # Load per-canonical-node examples
        })

    else:
        raise ValueError(f"Unknown node_type: {node_type}")

    return variables