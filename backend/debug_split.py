from pathlib import Path

# Hardcoded path based on project structure
path = Path("src/prompts/templates/global_system.md")
content = path.read_text(encoding="utf-8")

offset = 7600
print(f"--- TEXT AROUND OFFSET {offset} ---")
print(content[offset-100:offset+100])
