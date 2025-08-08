
def is_critique_node(canonical_node: str) -> bool:
    """Check if this canonical node is a critique node"""
    critique_nodes = ["ctx_critique", "psy_critique", "draft_critique"]
    return canonical_node in critique_nodes