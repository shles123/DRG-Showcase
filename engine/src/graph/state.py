from typing import Optional, Literal, List
from schemas import *
from pydantic import BaseModel

# TODO: Move to constants.py
PhaseProgress = Literal["pending", "in_progress", "done"]
PhaseName = Literal["crp", "pdmp", "rgp", "done"]
ExpertName = Literal[
    "crp_researcher", "crp_synthesizer", "crp_critiquer", 
    "pdmp_classifier", "pdmp_nudger", "pdmp_critiquer", 
    "rgp_generator", "rgp_finalizer", "rgp_critiquer"
]

class CrpState(BaseModel):
    status: PhaseProgress = "pending"
    retry_count: int = 0
    crp_research: Optional[ExpertOutputSchema] = None
    crp_synthesis: Optional[ExpertOutputSchema] = None
    crp_critique: Optional[ExpertOutputSchema] = None

class PdmpState(BaseModel):
    status: PhaseProgress = "pending"
    retry_count: int = 0
    pdmp_classifier: Optional[ExpertOutputSchema] = None
    pdmp_nudge: Optional[ExpertOutputSchema] = None
    pdmp_critique: Optional[ExpertOutputSchema] = None

class RgpState(BaseModel):
    status: PhaseProgress = "pending"
    retry_count: int = 0
    rgp_drafts: Optional[ExpertOutputSchema] = None
    rgp_finalized: Optional[ExpertOutputSchema] = None
    rgp_critique: Optional[ExpertOutputSchema] = None

class MainState(BaseModel):
    input_text: str
    context: Optional[str] = None
    psy_analysis: Optional[str] = None     
    nudge_strategy: Optional[str] = None
    response: Optional[str] = None
    cur_phase: PhaseName = "crp"
    cur_expert: Optional[ExpertName] = None
    selected_subskills: Optional[List[SubskillSchema]] = None
    step_order: int = 0
    
    # NOTE: nested substates
    crp: CrpState = CrpState()
    pdmp: PdmpState = PdmpState()
    rgp: RgpState = RgpState()
    
