import re
import json

def extract_json_block(text: str) -> dict:
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    json_str = match.group(1).strip() if match else text.strip()
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"⚠️ Failed to decode JSON:\n{json_str}")
        raise e