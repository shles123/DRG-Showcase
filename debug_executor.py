import sys
import os

sys.path.append(os.path.join(os.getcwd(), "src"))

from prompts.executor_prompt import build_executor_prompt
from utils.prompt_utils import load_subskill
from pydantic import BaseModel

class MockState(BaseModel):
    cur_stage: str = "crs"
    cur_canonical_node: str = "ctx_synthesis"  # CORRECTED
    messages: list = []
    
    input_text: str = "Sample Input"
    context: str = "Sample Context"

def debug():
    print("Testing prompt build...")
    state = MockState()
    skill_name = "emotional_tone_analysis"
    
    try:
        metadata = load_subskill(state.cur_stage, state.cur_canonical_node, skill_name)
        print(f"Loaded metadata for {skill_name}")
        
        prompt = build_executor_prompt(state, metadata, justification="Test Justification")
        print("Successfully built prompt!")
    except Exception as e:
        print(f"CRASHED: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug()
