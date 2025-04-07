from typing import TypedDict, Optional
from parsers import *

class Main_State(TypedDict):
    input_text: str
    context: dict
    psych_stage: dict
    response: str

class CRS_State(TypedDict):
    input_text: str
    crs_supervisor: Optional["crs_supervisor_response"]
    research: Optional["research_response"]
    context: Optional["context_response"]
    critique: dict

class PDMS_State(TypedDict):
    pdms_supervisor: dict
    stage_classifier: float
    nudge_generator: str
    critique: dict

class RDS_State(TypedDict):
    draft_generation: str
    draft_critique: dict
    