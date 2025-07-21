from pathlib import Path
from typing import List
import json

BASE = Path(__file__).resolve().parent.parent / "prompts" / "subskills"

def load_all_subskill_metadata(graph: str, node: str) -> List[dict]:
    folder = BASE / graph / node
    subskills = []
    for file in folder.glob("*.json"):
        with open(file) as f:
            data = json.load(f)
            subskills.append({
                "skill_name": data["skill_name"],
                "when_to_use": data["when_to_use"]
            })
    return subskills


def load_subskill(stage: str, node: str, skill_name: str) -> dict:
    file = BASE / stage / node / f"{skill_name}.json"
    if not file.exists():
        raise FileNotFoundError(f"No subskill {skill_name!r} in {stage}/{node}")
    data = json.loads(file.read_text())
    return {
        "skill_name":     data["skill_name"],
        "when_to_use":    data["when_to_use"],
        "prompt_text":    data["prompt_text"],
        "requires_tool":  data.get("requires_tool", False),
        "tool_names":     data.get("tool_names", []),
        "output_schema":  data["output_schema"],
    }