from typing import Optional, Literal, List, Any
from schemas import ExecutorOutputSchema, SubskillSchema
from schemas.aggregator import (
    BaseAggregatorSchema,
    CrpResearchAggregatorSchema,
    CrpSynthesisAggregatorSchema,
    CrpCritiqueAggregatorSchema,
    PdmpClassifierAggregatorSchema,
    PdmpNudgeAggregatorSchema,
    PdmpCritiqueAggregatorSchema,
    RgpGeneratorAggregatorSchema,
    RgpFinalizerAggregatorSchema,
    RgpCritiqueAggregatorSchema,
)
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
    # Executor outputs (_exe suffix)
    crp_research_exe: Optional[ExecutorOutputSchema] = None
    crp_synthesis_exe: Optional[ExecutorOutputSchema] = None
    crp_critique_exe: Optional[ExecutorOutputSchema] = None
    # Aggregator outputs (_agg suffix)
    crp_research_agg: Optional[CrpResearchAggregatorSchema] = None
    crp_synthesis_agg: Optional[CrpSynthesisAggregatorSchema] = None
    crp_critique_agg: Optional[CrpCritiqueAggregatorSchema] = None


class PdmpState(BaseModel):
    status: PhaseProgress = "pending"
    retry_count: int = 0
    # Executor outputs (_exe suffix)
    pdmp_classifier_exe: Optional[ExecutorOutputSchema] = None
    pdmp_nudge_exe: Optional[ExecutorOutputSchema] = None
    pdmp_critique_exe: Optional[ExecutorOutputSchema] = None
    # Aggregator outputs (_agg suffix)
    pdmp_classifier_agg: Optional[PdmpClassifierAggregatorSchema] = None
    pdmp_nudge_agg: Optional[PdmpNudgeAggregatorSchema] = None
    pdmp_critique_agg: Optional[PdmpCritiqueAggregatorSchema] = None


class RgpState(BaseModel):
    status: PhaseProgress = "pending"
    retry_count: int = 0
    # Executor outputs (_exe suffix)
    rgp_drafts_exe: Optional[ExecutorOutputSchema] = None
    rgp_finalized_exe: Optional[ExecutorOutputSchema] = None
    rgp_critique_exe: Optional[ExecutorOutputSchema] = None
    # Aggregator outputs (_agg suffix)
    rgp_drafts_agg: Optional[RgpGeneratorAggregatorSchema] = None
    rgp_finalized_agg: Optional[RgpFinalizerAggregatorSchema] = None
    rgp_critique_agg: Optional[RgpCritiqueAggregatorSchema] = None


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
