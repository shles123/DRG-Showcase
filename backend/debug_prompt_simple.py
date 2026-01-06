from pathlib import Path

# Hardcoded path based on project structure
path = Path("src/prompts/templates/global_system.md")
content = path.read_text(encoding="utf-8")

print(f"Length in chars: {len(content)}")
print(f"Approx tokens (char/4): {len(content)/4}")
print(f"Word count: {len(content.split())}")
print("--- LAST 100 CHARS ---")
print(content[-100:])
