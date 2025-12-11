import yaml
import re
from pathlib import Path

BASE_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
CANONICAL_NODES_DIR = BASE_PROMPTS / "canonical_nodes"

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
            # Fallback if yaml parsing fails, though we should probably raise
            print(f"Error parsing YAML in {path}: {e}")
    
    data["content"] = body.strip()
    
    # Parse headers in body if they mimic the old dictionary keys
    # Looking for # Explanation, # Aggregator Task, # Aggregator Output
    # Simple regex parser for H1 headers
    
    header_pattern = re.compile(r'^#\s+(.+)$', re.MULTILINE)
    headers = list(header_pattern.finditer(body))
    
    for i, match in enumerate(headers):
        header_name = match.group(1).strip().lower().replace(" ", "_")
        start = match.end()
        end = headers[i+1].start() if i + 1 < len(headers) else len(body)
        
        section_content = body[start:end].strip()
        data[header_name] = section_content

    return data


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