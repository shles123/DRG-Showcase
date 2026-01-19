import frontmatter
from pathlib import Path
from typing import List

from core.constants import GLOBAL_SYSTEM_PROMPT_PATH
from utils.logger import get_logger

logger = get_logger(__name__)

BASE_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"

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
    - 'content' key containing the full body text
    """
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    try:
        post = frontmatter.load(str(path))
        data = post.metadata
        data["content"] = post.content.strip()
    except Exception as e:
        logger.warning(f"Error parsing frontmatter in {path}: {e}")
        data = {"content": path.read_text(encoding="utf-8")}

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


def load_aggregator_instructions(expert: str) -> str:
    """
    Loads the aggregator instructions for a specific expert.
    Path: src/prompts/experts/{expert}/aggregator_instructions.md
    """
    file_path = BASE_PROMPTS / "experts" / expert / "aggregator_instructions.md"
    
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


def load_planner_instructions(expert: str) -> str:
    """
    Loads expert-specific planner instructions if available.
    Path: src/prompts/experts/{expert}/planner_instructions.md
    """
    file_path = BASE_PROMPTS / "experts" / expert / "planner_instructions.md"
    if file_path.exists():
        return file_path.read_text(encoding="utf-8")
    return ""