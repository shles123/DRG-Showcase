from typing import Any
from pydantic import BaseModel

def extract_state_value(state: BaseModel, field_name: str) -> Any:
    """
    Extract a value from state, looking in main state and substates.
    For aggregator fields (ending in _agg), returns the summary.
    """
    if hasattr(state, field_name):
        value = getattr(state, field_name)
        return _extract_clean_content(value, field_name)
    
    for substate in ["crp", "pdmp", "rgp"]:
        if hasattr(state, substate):
            sub = getattr(state, substate)
            if hasattr(sub, field_name):
                value = getattr(sub, field_name)
                return _extract_clean_content(value, field_name)
    return f"[Currently no available data for: {field_name}]"


def _extract_clean_content(value, field_name: str = "") -> str:
    """Extract summary from aggregator or content from value."""
    if value is None:
        return "No data available"
    
    # For aggregator outputs, get the summary
    if field_name.endswith('_agg') or hasattr(value, 'summary'):
        if hasattr(value, 'summary'):
            summary = value.summary
            if summary is None:
                return "[ERROR: summary is None - aggregation may have failed]"
            return str(summary)
    
    # For selected_draft (RGP finalizer)
    if hasattr(value, 'selected_draft'):
        return value.selected_draft
    
    if hasattr(value, 'content'):
        return value.content
    
    if isinstance(value, (str, int, float, bool)):
        return value
    
    # For executor outputs, show subskill count
    if hasattr(value, 'subskill_outputs'):
        count = len(value.subskill_outputs)
        return f"[ExecutorOutput: {count} subskill outputs]"
    
    return str(value)
