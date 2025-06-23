CANONICAL_PLANNER_TEMPLATES = {
    "research": {
        "stage": "crs",
        "explanation": "Research on a given topic",
        "tools": ["tavily_tool"],
        "required_fields": ["input_text", "current_context", "past_research",],

    },
}

def get_template_and_fields(canonical_name: str):
    try:
        return CANONICAL_PLANNER_TEMPLATES[canonical_name]
    except KeyError:
        raise ValueError(f"No planner prompt template found for canonical node: {canonical_name}")