import json
from typing import List, Any, Dict
from core.state_ops import extract_state_value

# --- CONFIGURATION MAPPINGS ---

# TODO: Move to constants.py or config.yaml
# Mapping for state field headers (used by format_agent_state)
HEADER_MAPPING = {
    "input_text": "### ORIGINAL INPUT TEXT ###",
    "context": "### CONTEXTUAL BACKGROUND ###",
    "crp_research": "### RESEARCH DISCOVERY ###",
    "crp_synthesis": "### CONTEXTUAL BRIEF ###",
    "crp_critique": "### CONTEXTUAL CRITIQUE ###",
    "pdmp_classifier": "### PSYCHOLOGICAL PROFILE ###",
    "pdmp_nudge": "### INTERVENTION STRATEGY ###",
    "pdmp_critique": "### CRITIQUE ANALYSIS ###",
    "rgp_drafts": "### DRAFT RESPONSE ###",
    "rgp_finalized": "### FINALIZED RESPONSE ###",
    "rgp_critique": "### DRAFT CRITIQUE ###"
}

# TODO: Move to constants.py
# Mapping of variable keys to human-readable labels for subskill output formatting
OUTPUT_FIELD_LABELS = {
    # Research
    "extracted_info": "Analysis",
    "identified_topics": "Topics",
    
    # Synthesis
    "synthesized_message": "Synthesis",
    
    # Critique
    "critique_analysis": "Critique Analysis",
    "threshold": "Threshold Score",
    "concern_flag": "Concerns Flag",
    
    # Psychological
    "stage_label": "Psych Development Stage",
    "developmental_signal": "Developmental Signal",
    "reasoning": "Reasoning",
    "nudge_strategy": "Nudge Strategy",
    "target_psychological_shift": "Target Shift",
    "addressed_issue": "Addressed Issue",
    "nudge_text": "Nudge Text",
    
    # Response Drafting
    "draft_content": "Draft",
    "feedback": "Feedback",
    "finalized_draft": "Finalized Draft"
}


def format_agent_state(state: Any, fields: List[str]) -> str:
    """
    Formats selected fields from the agent state into a clean Markdown string.
    
    Args:
        state: The agent state object (or dictionary).
        fields: A list of keys to extract and format.
        
    Returns:
        A string containing the formatted blocks separated by double newlines.
    """
    blocks = []
    
    for field in fields:
        header = HEADER_MAPPING.get(field, f"### {field.upper().replace('_', ' ')} ###")
        value = extract_state_value(state, field)
        
        # Determine formatting based on value type (optional polish)
        if isinstance(value, (dict, list)):
            try:
                value = json.dumps(value, indent=2, ensure_ascii=False)
            except:
                value = str(value)
        else:
            value = str(value)
            
        blocks.append(f"{header}\n{value}")
        
    return "\n\n".join(blocks)


def format_subskill_outputs(subskill_outputs: List[Dict]) -> str:
    """
    Formats subskill outputs using a dictionary-driven mapping for DRY compliance.
    
    Args:
        subskill_outputs: List of subskill output dictionaries.
        
    Returns:
        Formatted string with labeled output fields.
    """
    outputs_text = ""
    for i, output in enumerate(subskill_outputs, 1):
        skill_name = output.get('skill_name', f'Skill_{i}')
        outputs_text += f"\n--- {skill_name.upper()} ---\n"
        
        # 1. Handle special list types (Sources)
        if 'sources' in output:
            outputs_text += "Sources:\n"
            for src in output['sources']:
                # Handle both dict access and object attribute access
                title = src.get('title', 'Unknown') if isinstance(src, dict) else getattr(src, 'title', 'Unknown')
                url = src.get('url', 'Unknown') if isinstance(src, dict) else getattr(src, 'url', 'Unknown')
                outputs_text += f"  - {title} ({url})\n"
        
        # 2. Iterate through mapping for scalar fields
        for key, label in OUTPUT_FIELD_LABELS.items():
            if key in output:
                val = output[key]
                # Special handling for booleans
                if key == "concern_flag":
                    val = "Yes" if val else "No"
                outputs_text += f"{label}: {val}\n"
                
    return outputs_text


def format_template_variables(template: str, variables: dict) -> str:
    """
    Formats template variables using Python's string .format() method.
    
    Args:
        template: Raw template string with {variable} placeholders.
        variables: Dictionary of variable names to values.
        
    Returns:
        Formatted template string.
        
    Raises:
        KeyError: If a required variable is missing from the variables dict.
    """
    try:
        return template.format(**variables)
    except KeyError as e:
        raise KeyError(f"Missing required template variable: {e}")
