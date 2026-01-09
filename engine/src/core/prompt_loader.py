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

def load_all_subskill_metadata(graph: str, node: str) -> List[dict]:
    folder = SUBSKILL_BASE / graph / node
    subskills = []

    for file in folder.glob("*.md"):
        data = load_markdown_with_frontmatter(file)
        subskills.append({
            "skill_name": data.get("skill_name"),
            "when_to_use": data.get("when_to_use")
        })
    return subskills


def load_subskill(stage: str, node: str, skill_name: str) -> dict:
    file = SUBSKILL_BASE / stage / node / f"{skill_name}.md"
    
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


def load_few_shot_examples(node_type: str, canonical_node: str) -> str:
    """
    Loads few-shot examples with hierarchical fallback:
    1. src/prompts/few_shot/{node_type}/{canonical_node}.md
    2. src/prompts/few_shot/{node_type}/default.md
    """
    base_dir = BASE_PROMPTS / "few_shot" / node_type

    # 1. Try specific canonical node example
    specific_path = base_dir / f"{canonical_node}.md"
    if specific_path.exists():
        return specific_path.read_text(encoding="utf-8")

    # 2. Try default for that node type
    default_path = base_dir / "default.md"
    if default_path.exists():
        return default_path.read_text(encoding="utf-8")
    
    return ""