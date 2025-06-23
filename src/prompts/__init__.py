from .crs_supervisor import crs_supervisor_template
from .old_prompts.research import research_template
from .old_prompts.synthesize import synthesize_template
from .old_prompts.critique_context import critique_context_template
from .old_prompts.pdms_supervisor import pdms_supervisor_template
from .old_prompts.stage_classifier import stage_classifier_template
from .old_prompts.nudge_recommendation import nudge_recommendation_template
from .old_prompts.critique_psych import critique_psych_template
from .old_prompts.rds_supervisor import rds_supervisor_template
from .old_prompts.draft_generator import draft_generator_template
from .old_prompts.critique_draft import critique_draft_template

TEMPLATES = {
    "crs_supervisor": crs_supervisor_template,
    "research": research_template,
    "synthesize": synthesize_template,
    "critique_context": critique_context_template,
    "pdms_supervisor": pdms_supervisor_template,
    "stage_classifier": stage_classifier_template,
    "nudge_recommendation": nudge_recommendation_template,
    "critique_psych": critique_psych_template,
    "rds_supervisor": rds_supervisor_template,
    "draft_generator": draft_generator_template,
    "critique_draft": critique_draft_template

}

__all__ = [
    "critique_context",
    "critique_psych",
    "critique_draft",
    "crs_supervisor",
    "research",
    "synthesize",
    "pdms_supervisor",
    "stage_classifier",
    "nudge_recommendation",
    "rds_supervisor",
    "draft_generator",
]