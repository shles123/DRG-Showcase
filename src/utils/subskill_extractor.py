from pathlib import Path
from typing import List
import json

def load_subskill_metadata(graph: str, node: str) -> List[dict]:
    base = Path(__file__).resolve().parent.parent
    folder = base / "prompts" / "subskills" / graph / node
    subskills = []
    for file in folder.glob("*.json"):
        with open(file) as f:
            data = json.load(f)
            subskills.append({
                "skill_name": data["skill_name"],
                "when_to_use": data["when_to_use"],
                "prompt_text": data["prompt_text"],
                "requires_tool": data.get("requires_tool", False),
                "tool_names": data.get("tool_names", None),
            })
    return subskills