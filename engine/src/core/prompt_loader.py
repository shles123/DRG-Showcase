import re
import frontmatter
from pathlib import Path
from typing import List

from core.constants import GLOBAL_SYSTEM_PROMPT_PATH

BASE_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
SUBSKILL_BASE = BASE_PROMPTS / "subskills"

def load_prompt_string(relative_path: str) -> str:
    """
    Loads a raw text prompt from a file relative to src/prompts/
    """
    file_path = BASE_PROMPTS / relative_path
    return file_path.read_text(encoding="utf-8")

def load_markdown_with_frontmatter(path: Path) -> dict:
    """
    Loads a markdown file with YAML frontmatter.
    
    Returns a dict with:
    - Keys from the YAML frontmatter
    - Keys from parsed H1 headers in the markdown body (e.g. 'explanation', 'aggregator_task')
    - 'content' key containing the full body text
    """

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    # Use python-frontmatter to parse
    try:
        post = frontmatter.load(str(path))
        data = post.metadata
        body = post.content
    except Exception as e:
        print(f"Error parsing frontmatter in {path}: {e}")
        # Fallback to empty data / raw text if parse fails completely
        data = {}
        body = path.read_text(encoding="utf-8")
    
    data["content"] = body.strip()
    
    header_pattern = re.compile(r'^#\s+(.+)$', re.MULTILINE)
    headers = list(header_pattern.finditer(body))
    
    # helper to add section if check passes
    def add_section(name, content):
        data[name.strip().lower().replace(" ", "_")] = content.strip()

    if headers:
        for i, match in enumerate(headers):
            header_name = match.group(1)
            start = match.end()
            end = headers[i+1].start() if i + 1 < len(headers) else len(body)
            add_section(header_name, body[start:end])
    else:
        # Fallback: Parse common ALL CAPS headers (ROLE:, GOAL:, STEPS:) if no markdown headers found
        # This supports legacy subskill format
        caps_headers = list(re.finditer(r'^(ROLE|GOAL|STEPS):', body, re.MULTILINE))
        if caps_headers:
             for i, match in enumerate(caps_headers):
                header_name = match.group(1)
                start = match.end()
                end = caps_headers[i+1].start() if i + 1 < len(caps_headers) else len(body)
                add_section(header_name, body[start:end])

    return data

def load_template(file_path: str) -> str:
    """
    Loads a raw template from a file without any variable formatting.
    """

    path = BASE_PROMPTS / file_path
    return path.read_text(encoding="utf-8")

def get_global_system_context() -> str:
    path = BASE_PROMPTS / GLOBAL_SYSTEM_PROMPT_PATH
    return path.read_text(encoding="utf-8")

def load_all_skills_metadata(expert: str) -> List[dict]:
    """
    Loads metadata for all skills available to an expert.
    Path: src/prompts/experts/{expert}/skills/*.md
    """
    folder = BASE_PROMPTS / "experts" / expert / "skills"
    skills = []

    for file in folder.glob("*.md"):
        data = load_markdown_with_frontmatter(file)
        skills.append({
            "skill_name": data.get("skill_name"),
            "when_to_use": data.get("when_to_use")
        })
    return skills


def load_skill(expert: str, skill_name: str) -> dict:
    """
    Loads a specific skill definition.
    Path: src/prompts/experts/{expert}/skills/{skill_name}.md
    """
    file = BASE_PROMPTS / "experts" / expert / "skills" / f"{skill_name}.md"
    
    data = load_markdown_with_frontmatter(file)
    
    return {
        "skill_name":     data.get("skill_name"),
        "when_to_use":    data.get("when_to_use"),
        "subskill_prompt":    data.get("content", ""),
    }


def load_behavior_snippet(name: str) -> str:
    """
    Loads a raw behavior snippet from src/prompts/behaviors/
    """
    file_path = BASE_PROMPTS / "behaviors" / f"{name}.md"
    if not file_path.exists():
        raise FileNotFoundError(f"Behavior snippet not found: {name}")
    return file_path.read_text(encoding="utf-8")


def load_aggregator_task(expert: str) -> str:
    """
    Loads the aggregator task instructions for a specific expert.
    Path: src/prompts/experts/{expert}/aggregator_task.md
    """
    file_path = BASE_PROMPTS / "experts" / expert / "aggregator_task.md"
    
    if file_path.exists():
        return file_path.read_text(encoding="utf-8")
    
    return "Aggregator task not found."


def load_few_shot_examples(procedural_node_type: str, cur_expert: str, skill_name: str = "") -> str:
    """
    Loads few-shot examples from the experts directory.
    
    Paths:
    - planner: experts/{expert}/planner_few_shot.md
    - aggregator: experts/{expert}/aggregator_few_shot.md
    - executor: experts/{expert}/skills_fewshot/general_few_shot.md
               (Future: can use skill_name for specific skills)
    """
    expert_dir = BASE_PROMPTS / "experts" / cur_expert
    
    if procedural_node_type == "planner":
        file_path = expert_dir / "planner_few_shot.md"
    elif procedural_node_type == "aggregator":
        file_path = expert_dir / "aggregator_few_shot.md"
    elif procedural_node_type == "executor":
        # Currently mapping all executor calls to the general file
        # In future, can check for specific skill file first
        file_path = expert_dir / "skills_fewshot" / "general_few_shot.md"
    else:
        return ""
        
    if file_path.exists():
        return file_path.read_text(encoding="utf-8")
    
    return ""