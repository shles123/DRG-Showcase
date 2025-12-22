import json
import sys
import difflib

def get_system_prompt(logfile):
    with open(logfile, 'r') as f:
        for line in f:
            try:
                entry = json.loads(line)
                interaction = entry.get("interaction", {})
                inp = interaction.get("input", "")
                if inp.startswith("SYSTEM:"):
                    # Extract roughly the system part
                    # defined as text before "\n\n---\n\nHUMAN:"
                    parts = inp.split("\n\n---\n\nHUMAN:")
                    if len(parts) > 1:
                        return parts[0]
            except:
                continue
    return None

def compare(file1, file2):
    s1 = get_system_prompt(file1)
    s2 = get_system_prompt(file2)
    
    if s1 is None:
        print(f"No system prompt found in {file1}")
        return
    if s2 is None:
        print(f"No system prompt found in {file2}")
        return

    print(f"Length File 1: {len(s1)}")
    print(f"Length File 2: {len(s2)}")
    
    if s1 == s2:
        print("SUCCESS: System prompts are IDENTIAL.")
    else:
        print("FAILURE: System prompts DIFFER.")
        # Print first diff
        for i, (c1, c2) in enumerate(zip(s1, s2)):
            if c1 != c2:
                print(f"Difference at index {i}: '{c1}' vs '{c2}'")
                print(f"Context: {s1[i-10:i+10]}")
                break

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python compare_prompts.py <log1> <log2>")
        sys.exit(1)
    compare(sys.argv[1], sys.argv[2])
