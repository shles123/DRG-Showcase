import yaml
import re
import logging
from pathlib import Path
from typing import List

from core.constants import PROMPT_SPLIT_DELIMITER, GLOBAL_SYSTEM_PROMPT_PATH

BASE_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
CANONICAL_NODES_DIR = BASE_PROMPTS / "canonical_nodes"
SUBSKILL_BASE = BASE_PROMPTS / "subskills"

def load_prompt_string(relative_path: str) -> str:
    """
    Loads a raw text prompt from a file relative to src/prompts/
    """
    file_path = BASE_PROMPTS / relative_path
    if not file_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {file_path}")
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

    text = path.read_text(encoding="utf-8")
    
    # Split by the first two '---'
    parts = re.split(r'^---\s*$', text, maxsplit=2, flags=re.MULTILINE)
    
    data = {}
    body = text
    
    # Check if we have frontmatter (parts[0] should be empty string if starts with ---)
    if len(parts) >= 3:
        # parts[0] is empty (text before first ---)
        # parts[1] is yaml content
        # parts[2] is markdown content
        try:
            yaml_content = parts[1]
            data = yaml.safe_load(yaml_content) or {}
            body = parts[2]
        except yaml.YAMLError as e:
            print(f"Error parsing YAML in {path}: {e}")
    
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


def load_split_prompt(file_path: str, variables: dict) -> tuple[str, str]:
    """
    Loads a template, formats the variables, and splits it into 
    System and Human components based on a delimiter.
    """
    path = BASE_PROMPTS / file_path
    if not path.exists():
        # Try relative to project root interpretation if provided as such
        # The user provided "src/prompts/templates/..." which is relative to root
        # But BASE_PROMPTS is .../src/prompts. 
        # So "src/prompts/templates/..." relative to BASE_PROMPTS would be wrong.
        # Let's handle both or absolute.
        # If file_path starts with src/, assume project root relative.
        project_root = BASE_PROMPTS.parent.parent
        potential_path = project_root / file_path
        if potential_path.exists():
            path = potential_path
        else:
            # Try treating as relative to BASE_PROMPTS (legacy behavior for load_prompt_string)
            potential_path_2 = BASE_PROMPTS / file_path
            if potential_path_2.exists():
                path = potential_path_2
            else:
                 raise FileNotFoundError(f"Prompt file not found: {file_path}")

    with open(path, "r", encoding="utf-8") as f:
        full_text = f.read()
    
    # Format the variables into the text first
    try:
        formatted_text = full_text.format(**variables)
    except KeyError as e:
        logger.error(f"Missing variable for template {file_path}: {e}")
        raise

    # Split by the custom delimiter
    parts = formatted_text.split(PROMPT_SPLIT_DELIMITER)
    
    if len(parts) == 2:
        system_part = parts[0].strip()
        human_part = parts[1].strip()
    else:
        # Fallback: Treat entire text as System if no split found
        # (Or handle as requested: System=Text, Human="Proceed")
        system_part = formatted_text.strip()
        human_part = "Please proceed."

    return system_part, human_part

def get_global_system_context() -> str:
    path = BASE_PROMPTS / GLOBAL_SYSTEM_PROMPT_PATH
    if not path.exists():
        logger.warning(f"Global system context not found at {path}")
        return ""
    return path.read_text(encoding="utf-8")


def get_canonical_template(canonical_name: str) -> dict:
    """Get template for any canonical node (works for planner, executor, aggregator)"""
    file_path = CANONICAL_NODES_DIR / f"{canonical_name}.md"
    
    if not file_path.exists():
        raise ValueError(f"No template found for canonical node: {canonical_name} at {file_path}")
        
    return load_markdown_with_frontmatter(file_path)


def get_aggregator_template(canonical_name: str) -> dict:
    """Extract aggregator-specific fields from canonical template"""
    template = get_canonical_template(canonical_name)
    return {
        "task_description": template.get("aggregator_task", f"Aggregate outputs for {canonical_name}"),
        "output_format": template.get("aggregator_output", "Provide a comprehensive summary less than 100 words")
    }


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
    if not file.exists():
        raise FileNotFoundError(f"No subskill {skill_name!r} in {stage}/{node}")
    
    data = load_markdown_with_frontmatter(file)
    
    return {
        "skill_name":     data.get("skill_name"),
        "when_to_use":    data.get("when_to_use"),
        "prompt_text":    data.get("content", ""),
        "requires_tool":  data.get("requires_tool", False),
        "tool_names":     data.get("tool_names", []),
        "output_schema":  data.get("output_schema"),
    }