from typing import Any
from pydantic import BaseModel

def extract_state_value(state: BaseModel, field_name: str) -> Any:
    if hasattr(state, field_name):
        value = getattr(state, field_name)
        return _extract_clean_content(value)
    
    for substate in ["crs", "pdms", "rds"]:
        if hasattr(state, substate):
            sub = getattr(state, substate)
            if hasattr(sub, field_name):
                value =  getattr(sub, field_name)
                return _extract_clean_content(value)
    return f"[Currently no available data for: {field_name}]"


def _extract_clean_content(value) -> str:
    """Extract aggregate_summary if available, otherwise return the value as-is"""
    if value is None:
        return "No data available"
    
    if hasattr(value, 'aggregate_summary'):
        summary = value.aggregate_summary
        if summary is None:
            return "[ERROR: aggregate_summary is None - aggregation may have failed]"

        if hasattr(summary, 'content'):
            return summary.content
        return str(summary)
    
    if hasattr(value, 'content'):
        return value.content
    
    if isinstance(value, (str, int, float, bool)):
        return value
    
    if hasattr(value, 'outputs'):
        return "[ERROR: CanonicalNodeOutput has outputs but no aggregate_summary - aggregation failed]"
    
    return str(value)
