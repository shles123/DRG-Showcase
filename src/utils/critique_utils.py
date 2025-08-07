
def is_critique_node(canonical_node: str) -> bool:
    """Check if this canonical node is a critique node"""
    critique_nodes = ["critique_context", "critique_psych", "critique_draft"]
    return canonical_node in critique_nodes

def handle_critique_completion(state) -> None:
    """Handle critique completion logic - check threshold and update stage status"""
    current_stage = state.cur_stage
    canonical_node = state.cur_canonical_node
    
    # Get the appropriate stage state
    stage_state = getattr(state, current_stage)  # state.crs, state.pdms, or state.rds
    critique_output = getattr(stage_state, canonical_node)
    
    if critique_output and hasattr(critique_output, 'threshold_passed'):
        if critique_output.threshold_passed:
            print(f"Critique threshold passed for {canonical_node}! Marking {current_stage.upper()} as done.")
            stage_state.status = "done"
        else:
            print(f"Critique threshold not met for {canonical_node}. {current_stage.upper()} will continue.")
            # Reset to first canonical node of the stage to restart the loop
            state.cur_canonical_node = get_first_canonical_node(current_stage)

def get_first_canonical_node(stage: str) -> str:
    """Get the first canonical node for a stage to restart the loop"""
    stage_mapping = {
        "crs": "research",
        "pdms": "psych_dev", 
        "rds": "draft_generator"
    }
    return stage_mapping[stage]