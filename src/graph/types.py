from typing import TypedDict, Optional
from parsers import *
from pydantic import BaseModel


class CRSState(BaseModel):
    context: Optional["synthesize_response"] = None
    crs_supervisor: Optional["crs_supervisor_response"] = None
    research: Optional["research_response"] = None
    critique_context: Optional["critique_context_response"] = None

class PDMSState(BaseModel):
    pdms_supervisor: Optional["pdms_supervisor_response"] = None
    stage_classifier: Optional["stage_classifier_response"] = None
    nudge_recommendation: Optional["nudge_recommendation_response"] = None
    critique_psych: Optional["critique_psych_dev_response"] = None

class RDSState(BaseModel):
    rds_supervisor: Optional["rds_supervisor_response"] = None
    draft_generation: Optional["draft_generator_response"] = None
    draft_critique: Optional["critique_draft_response"] = None

class MainState(BaseModel):
    input_text: str
    context: Optional["synthesize_response"] = None
    psych_stage: Optional[str] = None
    response: Optional[str] = None
    
    # nested substates
    crs: CRSState = CRSState()
    pdms: PDMSState = PDMSState()
    rds: RDSState = RDSState()






# class Main_State(TypedDict):
#     input_text: str
#     context: Optional["synthesize_response"]
#     psych_stage: dict
#     response: str
#     # substates
#     crs_state: dict
#     pdms_state: dict
#     rds_state: dict

# class CRS_State(TypedDict):
#     input_text: str # \ 
#     crs_state: dict # | -> shared with parent

#     context: Optional["synthesize_response"]
#     crs_supervisor: Optional["crs_supervisor_response"]
#     research: Optional["research_response"]
#     critique_context: Optional["critique_context_response"]

# class PDMS_State(TypedDict):
#     input_text: str  # \ 
#     context: dict    #  | -> shared with parent 
#     pdms_state: dict # /

#     pdms_supervisor: Optional["pdms_supervisor_response"]
#     stage_classifier: Optional["stage_classifier_response"]
#     nudge_recommendation: Optional["nudge_recommendation_response"]
#     critique_psych: Optional["critique_psych_dev_response"]

# class RDS_State(TypedDict):
#     input_text: str  # \ 
#     crs_state: dict  # | -> shared with parent
#     psych_stage: str # |
#     rds_state: dict  # /
    
#     draft_generation: str
#     draft_critique: dict
    