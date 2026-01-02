import os
import json
import sqlite3
import argparse
from typing import List, Literal
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

# --- 1. Setup & Configuration ---
load_dotenv()

# Define paths relative to this script
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "alt_prompts.db"
RAW_ANALYSIS_PATH = BASE_DIR / "raw_analysis.jsonl"
OUTPUT_DIR = BASE_DIR / "generated_prompts"
PROMPT_MD_PATH = BASE_DIR / "generator_prompt_template.md"

# Attempt to import subskills, handle if missing
try:
    from sub_skills import subskills
except ImportError:
    print("⚠️  Warning: 'sub_skills.py' not found. Few-shot examples may fail.")
    subskills = {}

CANONICAL_NODES_LIST = [
    "CTX_RESEARCHER", "CTX_SYNTHESIZER", "CTX_CRITIQUE",
    "PSY_CLASSIFIER", "PSY_NUDGE", "PSY_CRITIQUE",
    "DRAFT_GENERATOR", "DRAFT_FINALIZER", "DRAFT_CRITIQUE"
]

NODE_EXPLANATIONS = {
    "CTX_RESEARCHER": "Parses post to identify references, worldviews, or claims needing context...",
    "CTX_SYNTHESIZER": "Integrates post + search snippets into a coherent narrative...",
    "CTX_CRITIQUE": "Red-teams the synthesis for blind spots...",
    "PSY_CLASSIFIER": "Classifies the speaker's STAGES level...",
    "PSY_NUDGE": "Formulates a skeletal psychological intervention strategy...",
    "PSY_CRITIQUE": "Audits the classification and nudge plan...",
    "DRAFT_GENERATOR": "Crafts 2-3 semi-structured response drafts...",
    "DRAFT_FINALIZER": "Polishes drafts into a single human-sounding reply...",
    "DRAFT_CRITIQUE": "Final safety and tone check..."
}

# --- 2. Data Models ---
class AltPrompt(BaseModel):
    skill_name: str
    when_to_use: str
    prompt_text: str

class ModelOutput(BaseModel):
    parent_node: str 
    alt_prompts: List[AltPrompt]


def init_db():
    """Creates the DB table if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alt_prompts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_node TEXT NOT NULL,
            skill_name TEXT NOT NULL,
            when_to_use TEXT NOT NULL,
            prompt_text TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_to_db(canonical_node, alt_prompt: AltPrompt):
    """Inserts a generated prompt into SQLite."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO alt_prompts (canonical_node, skill_name, when_to_use, prompt_text)
        VALUES (?, ?, ?, ?)
    ''', (canonical_node, alt_prompt.skill_name, alt_prompt.when_to_use, alt_prompt.prompt_text))
    conn.commit()
    conn.close()


def load_prompt_template():
    """
    Reads the Markdown file and splits it into System and Human messages.
    Relies on specific headers in the MD file to find the split points.
    """
    if not PROMPT_MD_PATH.exists():
        raise FileNotFoundError(f"Error: Could not find prompt template at: {PROMPT_MD_PATH}")

    content = PROMPT_MD_PATH.read_text(encoding="utf-8")


    system_marker = "## 🟢 System Prompt"
    human_marker = "## 👤 Human Prompt"

    try:
        parts = content.split(human_marker)
        
        if system_marker not in parts[0]:
             raise ValueError("Missing '## 🟢 System Prompt' header")
             
        system_part = parts[0].split(system_marker)[1].strip()
        
        human_part = parts[1].strip()

        return {"system": system_part, "human": human_part}

    except Exception as e:
        raise ValueError(
            f"❌ Formatting Error in generator_prompt.md: {e}\n"
            "Ensure it contains '## 🟢 System Prompt' and '## 👤 Human Prompt' headers."
        )

def generate_prompts():
    """Runs the LLM generation cycle."""
    print(f"🚀 Starting Prompt Generation...")
    
    try:
        template_data = load_prompt_template()
    except Exception as e:
        print(e)
        return

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(ModelOutput)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", template_data["system"]),
        ("human", template_data["human"]),
    ])

    if not RAW_ANALYSIS_PATH.exists():
        print(f"❌ Error: {RAW_ANALYSIS_PATH} not found.")
        return

    with open(RAW_ANALYSIS_PATH, 'r', encoding='utf-8') as f:
        examples = [json.loads(line) for line in f]

    # Iterate through raw analysis
    for i, example in enumerate(examples):
        print(f"\n📄 Processing Raw Analysis #{i+1}...")
        
        for node in CANONICAL_NODES_LIST:
            print(f"   Generating skills for: {node}...", end="\r")
            
            try:
                formatted_prompt = prompt.format_prompt(
                    CANONICAL_NODE=node,
                    CANONICAL_NODE_EXPLANATION=NODE_EXPLANATIONS.get(node, ""),
                    FEW_SHOT_EXAMPLES=subskills.get(node, ""),
                    RAW_ANALYSIS=example['raw_analysis']
                )
                
                response = structured_llm.invoke(formatted_prompt.to_messages())
                
                # Save results
                for alt in response.alt_prompts:
                    save_to_db(node, alt)
                
                print(f"   ✅ {node}: Generated {len(response.alt_prompts)} skills.    ")
                
            except Exception as e:
                print(f"   ❌ {node} Failed: {e}")

def export_files():
    """Reads DB and writes text files to the 'generated_prompts' folder."""
    
    # ✅ Create folder if missing
    if not OUTPUT_DIR.exists():
        OUTPUT_DIR.mkdir()
        print(f"📁 Created output folder: {OUTPUT_DIR.name}")

    print(f"\n📦 Exporting prompts to: {OUTPUT_DIR.name}/")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for node in CANONICAL_NODES_LIST:
        outfile = OUTPUT_DIR / f"{node.lower()}_subskills.txt"
        
        cursor.execute(
            "SELECT skill_name, when_to_use, prompt_text FROM alt_prompts WHERE canonical_node = ?", 
            (node,)
        )
        rows = cursor.fetchall()
        
        if rows:
            with open(outfile, "w", encoding="utf-8") as f:
                f.write(f"Sub-skills for {node}\n")
                f.write("=" * (14 + len(node)) + "\n\n")
                for name, when, text in rows:
                    f.write(f"Skill Name  : {name}\n")
                    f.write(f"When to Use : {when}\n")
                    f.write(f"Prompt Text :\n")
                    for line in text.splitlines():
                        f.write("    " + line + "\n")
                    f.write("\n" + "-"*40 + "\n\n")
            print(f"   → Wrote {outfile.name}")
        else:
            # Clean up empty files if they exist
            if outfile.exists():
                outfile.unlink()
            print(f"   (No skills found for {node})")
            
    conn.close()

# --- 6. Main Entry Point ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LoC Prompt Generator Tool")
    parser.add_argument("--mode", choices=["generate", "export", "all"], default="all", help="Action to perform")
    
    args = parser.parse_args()
    
    init_db()
    
    if args.mode in ["generate", "all"]:
        generate_prompts()
        
    if args.mode in ["export", "all"]:
        export_files()