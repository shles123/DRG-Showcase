from langchain.output_parsers import PydanticOutputParser
from .response_types import (
    CrsSupervisorResponse,
    ResearchResponse,
    SynthesizeResponse,
    CritiqueContextResponse,
    PdmsSupervisorResponse,
    StageClassifierResponse,
    NudgeRecommendationResponse,
    CritiquePsychDevResponse,
    RdsSupervisorResponse,
    DraftGeneratorResponse,
    CritiqueDraftResponse,
)

# These parser are used for integrating directly with the LLM
crs_supervisor_parser = PydanticOutputParser(pydantic_object=CrsSupervisorResponse)
research_parser = PydanticOutputParser(pydantic_object=ResearchResponse)
synthesize_parser = PydanticOutputParser(pydantic_object=SynthesizeResponse)
critique_context_parser = PydanticOutputParser(pydantic_object=CritiqueContextResponse)
pdms_supervisor_parser = PydanticOutputParser(pydantic_object=PdmsSupervisorResponse)
stage_classifier_parser = PydanticOutputParser(pydantic_object=StageClassifierResponse)
nudge_recommendation_parser = PydanticOutputParser(pydantic_object=NudgeRecommendationResponse)
critique_psych_parser = PydanticOutputParser(pydantic_object=CritiquePsychDevResponse)
rds_supervisor_parser = PydanticOutputParser(pydantic_object=RdsSupervisorResponse)
draft_supervisor_parser = PydanticOutputParser(pydantic_object=DraftGeneratorResponse)
critique_draft_parser = PydanticOutputParser(pydantic_object=CritiqueDraftResponse)

PARSER_BY_TEMPLATE = {
    "crs_supervisor": crs_supervisor_parser,
    "research":       research_parser,
    "synthesize":     synthesize_parser,
    "critique_context": critique_context_parser,
    "pdms_supervisor": pdms_supervisor_parser,
    "stage_classifier": stage_classifier_parser,
    "nudge_recommendation": nudge_recommendation_parser,
    "critique_psych": critique_psych_parser,
    "rds_supervisor": rds_supervisor_parser,
    "draft_generator": draft_supervisor_parser,
    "critique_draft": critique_draft_parser
}