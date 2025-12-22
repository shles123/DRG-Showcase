from typing import List, Any
from utils.state_utils import extract_state_value

HEADER_MAPPING = {
    "input_text": "### ORIGINAL INPUT TEXT ###",
    "ctx_research": "### CONTEXTUAL RESEARCH FINDINGS ###",
    "ctx_synthesis": "### SYNTHESIZED CONTEXT ###",
    "context": "### CONTEXTUAL BACKGROUND ###",
    "psy_profile": "### PSYCHOLOGICAL PROFILE ###",
    "psy_analysis": "### PSYCHOLOGICAL ANALYSIS ###",
    "psy_classifier": "### PSYCHOLOGICAL CLASSIFICATION ###",
    "psy_nudge": "### STRATEGIC NUDGE BLUEPRINT ###",
    "draft_generator": "### DRAFT OPTIONS ###"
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
        # Get header
        header = HEADER_MAPPING.get(field, f"### {field.upper().replace('_', ' ')} ###")
        
        # Get value
        value = extract_state_value(state, field)
        
        # Handle empty/None
        if value is None or (isinstance(value, str) and not value.strip()) or (isinstance(value, (list, dict)) and not value):
            value = "No data available yet."
        
        # Determine formatting based on value type (optional polish)
        if isinstance(value, (dict, list)):
            import json
            # If it's a complex object, make it pretty json or str
            try:
                value = json.dumps(value, indent=2, ensure_ascii=False)
            except:
                value = str(value)
        else:
            value = str(value)
            
        blocks.append(f"{header}\n{value}")
        
    return "\n\n".join(blocks)
