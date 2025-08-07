from typing import TypedDict, Optional, Literal, List
from parsers import *
from pydantic import BaseModel

StageProgress = Literal["pending", "in_progress", "done"]
StageName = Literal["crs", "pdms", "rds"]
CanonicalNodeName = Literal["ctx_researcher", "ctx_synthesize", "ctx_critique", "psy_classifier", "psy_nudge", "psy_critique", "draft_generator", "draft_finalizer", "draft_critique"]

class CrsState(BaseModel):
    status: StageProgress = "pending"
    ctx_research: Optional["CanonicalNodeOutput"] = None
    ctx_synthesis: Optional["CanonicalNodeOutput"] = None
    ctx_critique: Optional["CanonicalNodeOutput"] = None

class PdmsState(BaseModel):
    status: StageProgress = "pending"
    psy_classifier: Optional[str] = None
    psy_nudge: Optional[str] = None
    psy_critique: Optional[str] = None

class RdsState(BaseModel):
    status: StageProgress = "pending"
    draft_generation: Optional[str] = None
    draft_finalizer: Optional[str] = None
    draft_critique: Optional[str] = None

class MainState(BaseModel):
    input_text: str
    context: Optional[str] = None
    psy_analysis: Optional[str] = None
    response: Optional[str] = None
    cur_stage: StageName = "crs"
    cur_canonical_node: Optional[CanonicalNodeName] = None
    selected_subskills: Optional[List[SelectedSkill]] = None
    
    # nested substates
    crs: CrsState = CrsState()
    pdms: PdmsState = PdmsState()
    rds: RdsState = RdsState()
    