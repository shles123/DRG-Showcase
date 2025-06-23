from typing import TypedDict, Optional, Literal, List
from parsers import *
from pydantic import BaseModel

class CrsState(BaseModel):
    context: Optional["SynthesizeResponse"] = None
    crs_supervisor: Optional["CrsSupervisorResponse"] = None
    research: Optional["ResearchResponse"] = None
    critique_context: Optional["CritiqueContextResponse"] = None

class PdmsState(BaseModel):
    pdms_supervisor: Optional["PdmsSupervisorResponse"] = None
    stage_classifier: Optional["StageClassifierResponse"] = None
    nudge_recommendation: Optional["NudgeRecommendationResponse"] = None
    critique_psych: Optional["CritiquePsychDevResponse"] = None

class RdsState(BaseModel):
    rds_supervisor: Optional["RdsSupervisorResponse"] = None
    draft_generation: Optional["DraftGeneratorResponse"] = None
    draft_critique: Optional["CritiqueDraftResponse"] = None

class MainState(BaseModel):
    cur_subgraph: Optional[Literal["crs", "pdms", "rds"]] = None
    cur_canonical_node: Optional[Literal["research", "synthesize", "critique_context", "psych_dev", "nudge", "critique_psych", "draft_generator", "draft_finalizer", "critique_draft"]] = None
    selected_subskills: Optional["PlannerResponse"] = None
    input_text: str
    context: Optional["SynthesizeResponse"] = None
    psych_stage: Optional[str] = None
    response: Optional[str] = None
    
    # nested substates
    crs: CrsState = CrsState()
    pdms: PdmsState = PdmsState()
    rds: RdsState = RdsState()
    