from pathlib import Path
from typing import List
import json
from utils.prompt_utils import load_markdown_with_frontmatter

BASE = Path(__file__).resolve().parent.parent / "prompts" / "subskills"

def load_all_subskill_metadata(graph: str, node: str) -> List[dict]:
    folder = BASE / graph / node
    subskills = []

    for file in folder.glob("*.md"):
        data = load_markdown_with_frontmatter(file)
        subskills.append({
            "skill_name": data.get("skill_name"),
            "when_to_use": data.get("when_to_use")
        })
    return subskills


def load_subskill(stage: str, node: str, skill_name: str) -> dict:
    file = BASE / stage / node / f"{skill_name}.md"
    if not file.exists():
        raise FileNotFoundError(f"No subskill {skill_name!r} in {stage}/{node}")
    
    data = load_markdown_with_frontmatter(file)
    
    return {
        "skill_name":     data.get("skill_name"),
        "when_to_use":    data.get("when_to_use"),
        "prompt_text":    data.get("content", ""), # The markdown body is the prompt text
        "requires_tool":  data.get("requires_tool", False),
        "tool_names":     data.get("tool_names", []),
        "output_schema":  data.get("output_schema"),
    }