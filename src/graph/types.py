from typing import TypedDict, Optional
from parsers import *

class Main_State(TypedDict):
    input_text: str
    context: Optional["synthesize_response"]
    psych_stage: dict
    response: str
    crs_state: dict
    pdms_state: dict
    rds_state: dict

class CRS_State(TypedDict):
    input_text: str # \ 
    crs_state: dict # | -> shared with parent

    context: Optional["synthesize_response"]
    crs_supervisor: Optional["crs_supervisor_response"]
    research: Optional["research_response"]
    critique: Optional["critique_response"]

class PDMS_State(TypedDict):
    input_text: str  # \ 
    context: dict    #  | -> shared with parent 
    pdms_state: dict # /

    pdms_supervisor: dict
    stage_classifier: float
    nudge_generator: str
    critique: dict

class RDS_State(TypedDict):
    input_text: str  # \ 
    crs_state: dict  # | -> shared with parent
    psych_stage: str # |
    rds_state: dict  # /
    
    draft_generation: str
    draft_critique: dict
    