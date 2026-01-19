from typing import Any, List, Dict
from pydantic import BaseModel
from core.formatting import format_agent_state, format_subskill_outputs, format_template_variables
from langchain_core.messages import HumanMessage, SystemMessage
from core.prompt_loader import (
    get_global_system_context,
    load_all_skills_metadata, 
    load_template,
    load_skill,
    load_few_shot_examples,
    load_aggregator_instructions,
    load_planner_instructions,
)
from core.constants import (
    EXECUTOR_TEMPLATE_PATH,
    PLANNER_TEMPLATE_PATH,
    AGGREGATOR_TEMPLATE_PATH,
    PLANNER_MIN_SUBSKILLS,
    PLANNER_MAX_SUBSKILLS
)
from core.node_registry import get_required_fields, get_node_tools
from core.system_cache import get_cache_name


def build_node_messages(state: BaseModel, node_type: str, **kwargs) -> List:
    """
    End-to-end assembly of messages for LLM query.
    
    Structure:
    1. System Message 1: Global Identity (skipped if explicit cache is active)
    2. System Message 2: Node Instructions (template + expert instructions + few-shots)
    3. Human Message: General Context + Phase Progress + Input Reminder
    """
    messages = []
    
    # --- System Message 1: Global Identity ---
    if not get_cache_name():
        messages.append(SystemMessage(content=get_global_system_context()))
    
    # --- System Message 2: Node Instructions ---
    instructions = _get_procedural_instruction(state, node_type, **kwargs)
    messages.append(SystemMessage(content=instructions))
    
    # --- Human Message: All Context ---
    human_content = _build_human_message(state, node_type, **kwargs)
    messages.append(HumanMessage(content=human_content))
    
    return messages


def _build_human_message(state: BaseModel, node_type: str, **kwargs) -> str:
    """
    Constructs the Human Message with:
    1. General Context (cross-phase sticky context)
    2. Phase Progress (current phase state)
    """
    parts = []
    
    # 1. General Context (cross-phase)
    general_ctx = _get_general_context(state)
    if general_ctx:
        parts.append(general_ctx)
    
    # 2. Phase Progress
    phase_progress = _get_dynamic_context(state, node_type, **kwargs)
    parts.append(phase_progress)
    
    return "\n\n---\n\n".join(parts)

def _get_procedural_instruction(state: BaseModel, node_type: str, **kwargs) -> str:
    """
    Builds node instructions for System Message 2.
    For planner: includes template + expert instructions + subskills + few-shots
    """
    expert = state.cur_expert
    
    if node_type == "planner":
        raw_template = load_template(PLANNER_TEMPLATE_PATH)
        available_subskills = load_all_skills_metadata(expert)
        subskills_text = "\n".join([f'- `{s["skill_name"]}`: {s["when_to_use"]}' for s in available_subskills])
        
        # Load expert-specific planner instructions
        planner_instructions = load_planner_instructions(expert)
        
        # Load few-shot examples for injection into template
        few_shot_examples = load_few_shot_examples("planner", expert)
        
        system_vars = {
            "expert": expert,
            "phase": state.cur_phase,
            "available_subskills": subskills_text,
            "min_subskills": PLANNER_MIN_SUBSKILLS,
            "max_subskills": PLANNER_MAX_SUBSKILLS,
            "planner_instructions": planner_instructions,
            "few_shot_examples": few_shot_examples,
        }
        return format_template_variables(raw_template, system_vars)

    elif node_type == "aggregator":
        raw_template = load_template(AGGREGATOR_TEMPLATE_PATH)
        aggregator_instructions = load_aggregator_instructions(expert)
        
        # Load few-shot examples
        few_shot_examples = load_few_shot_examples("aggregator", expert)
        
        system_vars = {
            "expert": expert,
            "phase": state.cur_phase,
            "aggregator_instructions": aggregator_instructions,
            "few_shot_examples": few_shot_examples if few_shot_examples else "",
        }
        return format_template_variables(raw_template, system_vars)

    elif node_type == "executor":
        skill_name = kwargs.get("skill_name")
        if not skill_name:
            raise ValueError("Executor requires 'skill_name' kwarg.")
            
        justification = kwargs.get("justification", "")
        metadata = load_skill(expert, skill_name)  
        
        raw_prompt = metadata.get("subskill_prompt", "No prompt content.")
        raw_template = load_template(EXECUTOR_TEMPLATE_PATH)
        
        # Load few-shot examples
        few_shot_examples = load_few_shot_examples("executor", expert, skill_name)
        
        system_vars = {
            "expert": expert,
            "skill_name": skill_name,
            "justification": justification,
            "subskill_prompt": raw_prompt,

            "few_shot_examples": few_shot_examples if few_shot_examples else "",
        }
        return format_template_variables(raw_template, system_vars)
        
    else:
        raise ValueError(f"Unknown node_type: {node_type}")


def _get_general_context(state: BaseModel) -> str:
    """
    Builds cross-phase general context that persists across phases.
    Uses MainState fields: input_text, context, psy_analysis, nudge_strategy
    """
    parts = []
    
    # Always include input_text
    if hasattr(state, 'input_text') and state.input_text:
        parts.append(f"### ORIGINAL INPUT TEXT\n{state.input_text}")
    
    # context = synthesis summary (populated after CRP)
    if hasattr(state, 'context') and state.context:
        parts.append(f"### CONTEXTUAL SYNTHESIS\n{state.context}")
    
    # psy_analysis + nudge_strategy (populated after PDMP)
    if hasattr(state, 'psy_analysis') and state.psy_analysis:
        parts.append(f"### PSYCHOLOGICAL ANALYSIS\n{state.psy_analysis}")
    if hasattr(state, 'nudge_strategy') and state.nudge_strategy:
        parts.append(f"### NUDGE STRATEGY\n{state.nudge_strategy}")
    
    if parts:
        return "### GENERAL CONTEXT\nThe following context is active for the entire session.\n\n" + "\n\n".join(parts)
    return ""


def _get_dynamic_context(state: BaseModel, node_type: str, **kwargs) -> str:
    """Builds phase-specific context (current phase state)."""
    expert = state.cur_expert
    
    if node_type == "planner":
        required_fields = get_required_fields(expert)
        accumulated_state = format_agent_state(state, required_fields)
        return f"### PHASE PROGRESS\n{accumulated_state}"

    elif node_type == "aggregator":
        subskill_outputs = kwargs.get("subskill_outputs", [])
        outputs_text = format_subskill_outputs(subskill_outputs)
        return f"### SUBSKILL OUTPUTS\n{outputs_text}"

    elif node_type == "executor":
        required_fields = get_required_fields(expert)
        accumulated_state = format_agent_state(state, required_fields)
        return f"### PHASE PROGRESS\n{accumulated_state}"
        
    else:
        raise ValueError(f"Unknown node_type: {node_type}")