from typing import Optional, Literal, List
from schemas import *
from pydantic import BaseModel

# TODO: Move to constants.py
StageProgress = Literal["pending", "in_progress", "done"]
StageName = Literal["crs", "pdms", "rds", "done"]
CanonicalNodeName = Literal["ctx_research", "ctx_synthesis", "ctx_critique", "psy_classifier", "psy_nudge", "psy_critique", "draft_generator", "draft_finalizer", "draft_critique"]

class CrsState(BaseModel):
    status: StageProgress = "pending"
    retry_count: int = 0
    ctx_research: Optional[CanonicalNodeSchema] = None
    ctx_synthesis: Optional[CanonicalNodeSchema] = None
    ctx_critique: Optional[CanonicalNodeSchema] = None

class PdmsState(BaseModel):
    status: StageProgress = "pending"
    retry_count: int = 0
    psy_classifier: Optional[CanonicalNodeSchema] = None
    psy_nudge: Optional[CanonicalNodeSchema] = None
    psy_critique: Optional[CanonicalNodeSchema] = None

class RdsState(BaseModel):
    status: StageProgress = "pending"
    retry_count: int = 0
    draft_responses: Optional[CanonicalNodeSchema] = None
    draft_finalized: Optional[CanonicalNodeSchema] = None
    draft_critique: Optional[CanonicalNodeSchema] = None

class MainState(BaseModel):
    input_text: str
    context: Optional[str] = None
    psy_analysis: Optional[str] = None     
    nudge_strategy: Optional[str] = None
    response: Optional[str] = None
    cur_stage: StageName = "crs"
    cur_canonical_node: Optional[CanonicalNodeName] = None
    selected_subskills: Optional[List[SubskillSchema]] = None
    step_order: int = 0
    
    # NOTE: nested substates
    crs: CrsState = CrsState()
    pdms: PdmsState = PdmsState()
    rds: RdsState = RdsState()
    
