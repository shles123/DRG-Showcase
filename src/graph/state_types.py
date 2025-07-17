from typing import TypedDict, Optional, Literal, List
from parsers import *
from pydantic import BaseModel

StageProgress = Literal["pending", "in_progress", "done"]
StageName = Literal["crs", "pdms", "rds"]
CanonicalNodeName = Literal["research", "synthesize", "critique_context", "psych_dev", "nudge", "critique_psych", "draft_generator", "draft_finalizer", "critique_draft"]

class CrsState(BaseModel):
    status: StageProgress = "pending"
    context: Optional["AggregatedSynthesis"] = None
    research: Optional["AggregatedResearch"] = None
    critique_context: Optional["AggregatedCritiqueContext"] = None

class PdmsState(BaseModel):
    status: StageProgress = "pending"
    stage_classifier: Optional[str] = None
    nudge_recommendation: Optional[str] = None
    critique_psych: Optional[str] = None

class RdsState(BaseModel):
    status: StageProgress = "pending"
    draft_generation: Optional[str] = None
    draft_finalizer: Optional[str] = None
    draft_critique: Optional[str] = None

class MainState(BaseModel):
    input_text: str
    context: Optional[str] = None
    psych_stage: Optional[str] = None
    response: Optional[str] = None
    cur_stage: StageName = "crs"
    cur_canonical_node: Optional[CanonicalNodeName] = None
    selected_subskills: Optional["PlannerOutput"] = None
    
    # nested substates
    crs: CrsState = CrsState()
    pdms: PdmsState = PdmsState()
    rds: RdsState = RdsState()
    