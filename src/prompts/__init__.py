from .crs_supervisor import crs_supervisor_template
from .research import research_template
from .synthesize import synthesize_template
from .critique_context import critique_context_template
from .pdms_supervisor import pdms_supervisor_template
from .stage_classifier import stage_classifier_template
# from .nudge_recommendation import nudge_recommendation_template
# from .critique_psych_dev import critique_psych_dev_template

TEMPLATES = {
    "crs_supervisor": crs_supervisor_template,
    "research": research_template,
    "synthesize": synthesize_template,
    "critique_context": critique_context_template,
    "pdms_supervisor": pdms_supervisor_template,
    "stage_classifier": stage_classifier_template,
    # "nudge_generator": nudge_generator_template,
    # "critique_psych_dev": critique_psych_dev_template,
}