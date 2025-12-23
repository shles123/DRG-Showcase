from core.loader import get_canonical_template, load_prompt_string
from core.formatting import format_agent_state
from pydantic import BaseModel

def prepare_executor_variables(state: BaseModel, metadata: dict, justification: str) -> dict:
    template = get_canonical_template(state.cur_canonical_node)
    # required_fields = template["required_fields"] # unused in new template? 
    # The old template used {field_blocks}, but the NEW template uses {input_context} directly.
    # The user's new template: 
    # **Input Data:**
    # {input_context}
    # But wait, input_context logic in user's nodes.py snippet was:
    # "input_context": state.context if state.context else state.input_text
    
    # The OLD code used format_agent_state(state, required_fields). 
    # Does the user want identifying field blocks or just raw context?
    # User snippet: "input_context": state.context if state.context else state.input_text
    # This implies we MIGHT lose structured data if we just dump context string.
    # However, I will follow the user's snippet logic for "input_context".

    # Conditional Tool Guidance & Constraints
    tool_guidance = ""
    output_constraints = ""
    
    if metadata.get("requires_tool", False):
        # Path A: Research (Needs Tools + Reasoning)
        tool_guidance = (
            "### TOOL USAGE\n"
            "5. **Tool Usage:** You MUST batch all search queries into a single parallel tool call in your very first response. "
            "**CRITICAL:** You MUST end your execution by calling the `Submit_Final_Report` tool with your final answer. "
            "If forced to stop, call the tool IMMEDIATELY."
        )
        # Research needs CoT to plan searches, so we don't ban it, but we ask for conciseness.
        output_constraints = (
            "### OUTPUT CONSTRAINTS\n"
            "1. **CONCISENESS:** Keep your internal reasoning brief and focused on search planning.\n"
            "2. **TOOL FIRST:** Prioritize calling tools over lengthy explanations."
        )
    else:
        # Path B: Standard (Schema Only, No CoT)
        output_constraints = (
            "### OUTPUT CONSTRAINTS\n"
            "1. **NO PREAMBLE:** Do not start with 'Here is the result.'\n"
            "2. **NO CHAIN OF THOUGHT:** Do not explain your reasoning process.\n"
            "3. **SCHEMA ADHERENCE:** Your output must strictly follow the required schema.\n"
            "4. **DIRECT EXECUTION:** Output *only* the final JSON object."
        )

    # Fallback for role/goal/steps if not parsed from metadata
    role = metadata.get("role", f"Executor for {metadata['skill_name']}")
    goal = metadata.get("goal", "Execute the steps below.")
    steps = metadata.get("steps", metadata.get("prompt_text", "No steps provided."))

    input_context = _resolve_input_context(state)

    return {
        "skill_name": metadata["skill_name"],
        "role": role,
        "goal": goal,
        "steps": steps,
        "tool_guidance": tool_guidance,
        "output_constraints": output_constraints,
        # Human side
        "justification": justification,
        "input_context": input_context
    }


def _resolve_input_context(state: BaseModel) -> str:
    """
    Determines the correct input context based on the current canonical node.
    This fixes the issue where intermediate steps (like critique) were seeing 
    raw input instead of the synthesis output.
    """
    node = getattr(state, "cur_canonical_node", None)
    
    # helper to safely get aggregate summary
    def get_summary(stage, node_name):
        stage_obj = getattr(state, stage, None)
        if not stage_obj: return None
        node_obj = getattr(stage_obj, node_name, None)
        return getattr(node_obj, "aggregate_summary", None)

    # 1. CRS Stage
    if node == "ctx_research":
        return getattr(state, "input_text", "")
    elif node == "ctx_synthesis":
        return get_summary("crs", "ctx_research") or "No research findings available."
    elif node == "ctx_critique":
        return get_summary("crs", "ctx_synthesis") or "No synthesis available to critique."
    
    # 2. PDMS Stage 
    # (starts using state.context which is set after CRS is done)
    elif node == "psy_classifier":
        return getattr(state, "context", "") or "No context available."
    elif node == "psy_nudge":
        return get_summary("pdms", "psy_classifier") or "No psychological classification available."
    elif node == "psy_critique":
        return get_summary("pdms", "psy_nudge") or "No nudge available to critique."
        
    # 3. RDS Stage
    elif node == "draft_generator":
        # Generator usually needs Context + Psy Profile
        ctx = getattr(state, "context", "")
        # You might also want to append psy_nudge or analysis here if the prompt expects it
        # reusing state.context for now as primary input
        return ctx
    elif node == "draft_finalizer":
        return get_summary("rds", "draft_generator") or "No draft available."
    elif node == "draft_critique":
        return get_summary("rds", "draft_finalizer") or "No finalized draft to critique."

    # Fallback
    return getattr(state, "input_text", "")
