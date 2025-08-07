from typing import Any
from pydantic import BaseModel

def extract_state_value(state: BaseModel, field_name: str) -> Any:
    if hasattr(state, field_name):
        return getattr(state, field_name)
    
    for substate in ["crs", "pdms", "rds"]:
        if hasattr(state, substate):
            sub = getattr(state, substate)
            if hasattr(sub, field_name):
                return getattr(sub, field_name)
    return f"[Missing: {field_name}]"
