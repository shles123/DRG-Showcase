from tools import tavily_tool

def extract_crs_supervisor_kwargs(state):
    return {
      "input_text":      state.input_text,
      "current_context": state.crs.context or "No context done yet",
      "critique":        state.crs.critique_context or "No critique done yet",
      "research":        state.crs.research or "No research done yet",
    }

def extract_research_kwargs(state):
    return {
        "input_text":      state.input_text,
        "current_context": state.crs.context or "No context done yet",
        "past_research":   state.crs.research or "No previous research",
        "tools":          "tavily_tool",
        "tool_names":     [tavily_tool.name]
    }

def extract_synthesize_kwargs(state):
    return {
        "input_text":      state.input_text,
        "current_context": state.crs.context or "No context done yet",
        "past_research":   state.crs.research or "No previous research",
    }

def extract_critique_context_kwargs(state):
    return {
        "input_text":      state.input_text,
        "current_context": state.crs.context or "No context done yet",
    }

def extract_pdms_supervisor_kwargs(state):
    return {
        "input_text": state.input_text,
        "context": state.context,
        "stage_classification": state.pdms.stage_classifier or "No stage classifier done yet",
        "nudge_recommendation": state.pdms.nudge_recommendation or "No nudge recommendation done yet",
        "critique_psych": state.pdms.critique_psych or "No critique done yet",
        "input_text": state.input_text
    }

def extract_stage_classifier_kwargs(state):
    return {
        "context": state.context or  "No context done yet",
        "input_text": state.input_text
    }

def extract_nudge_recommendation_kwargs(state):
    return {
        "input_text": state.input_text,
        "context": state.context or  "No context done yet",
        "psych_stage": state.pdms.stage_classifier or "No stage classifier done yet"
    }

def extract_critique_psych_kwargs(state):
    return {
        "input_text": state.input_text,
        "context": state.context,
        "psych_stage": state.pdms.stage_classifier or "No stage classifier done yet",
        "nudge_recommendation": state.pdms.nudge_recommendation or "No nudge recommendation done yet"
    }

def extract_rds_supervisor_kwargs(state):
    return {
        "draft_generation": state.rds.draft_generation or "No draft generation done yet",
        "draft_critique": state.rds.draft_critique or "No draft critique done yet"
    }

def extract_draft_generator_kwargs(state):
    return {
        "input_text": state.input_text,
        "context": state.context,
        "psych_stage": state.psych_stage,
        "nudge_recommendation": state.pdms.nudge_recommendation,
        "draft_generation": state.rds.draft_generation or "No draft generation done yet",
        "draft_critique": state.rds.draft_critique or "No draft critique done yet"
    }

def extract_critique_draft_kwargs(state):
    return {
        "input_text": state.input_text,
        "context": state.context,
        "psych_stage": state.psych_stage,
        "nudge_recommendation": state.pdms.nudge_recommendation,
        "draft_generation": state.rds.draft_generation or "No draft generation done yet",
        "draft_critique": state.rds.draft_critique or "No draft critique done yet"
    }


EXTRACTOR_BY_TEMPLATE = {
    "crs_supervisor": extract_crs_supervisor_kwargs,
    "research":       extract_research_kwargs,
    "synthesize":     extract_synthesize_kwargs,
    "critique_context": extract_critique_context_kwargs,
    "pdms_supervisor": extract_pdms_supervisor_kwargs,
    "stage_classifier": extract_stage_classifier_kwargs,
    "nudge_recommendation": extract_nudge_recommendation_kwargs,
    "critique_psych": extract_critique_psych_kwargs,
    "rds_supervisor": extract_rds_supervisor_kwargs,
    "draft_generator": extract_draft_generator_kwargs,
    "critique_draft": extract_critique_draft_kwargs
}