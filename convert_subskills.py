import json
import yaml
from pathlib import Path

BASE = Path("src/prompts/subskills")

def custom_dump(data):
    return yaml.dump(data, default_flow_style=False, sort_keys=False, allow_unicode=True)

for json_file in BASE.rglob("*.json"):
    print(f"Converting {json_file}")
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    # Extract prompt_text as body
    prompt_text = data.pop("prompt_text", "")
    
    # Everything else goes to frontmatter
    # Clean up fields if needed?
    
    md_file = json_file.with_suffix(".md")
    
    with open(md_file, 'w') as f:
        f.write("---\n")
        f.write(custom_dump(data))
        f.write("---\n")
        f.write(prompt_text)
        f.write("\n")
    
    # Optionally remove json file?
    # os.remove(json_file)
    json_file.unlink()

print("Conversion complete.")
