from pydantic import BaseModel, Field
from .base import BaseAggregatorSchema


class DraftCandidate(BaseModel):
    """A single draft candidate with metadata."""
    skill_name: str = Field(..., description="Name of the skill that generated this draft")
    draft_content: str = Field(..., description="The draft social media response")
    key_approach: str = Field(..., description="Brief description of the approach used")


class RgpGeneratorAggregatorSchema(BaseAggregatorSchema):
    """
    Aggregator schema for RGP generator expert.
    Collects all draft candidates for the finalizer to polish individually.
    """
    draft_candidates: list[DraftCandidate] = Field(..., description="List of all draft candidates from subskills")


class PolishedDraft(BaseModel):
    """A polished draft with confidence score."""
    skill_name: str = Field(..., description="Name of the skill that polished this draft")
    polished_content: str = Field(..., description="The polished social media response")
    confidence_score: float = Field(..., description="Confidence score (0.0-1.0) for this draft")
    rationale: str = Field(..., description="Why this polish approach was effective")


class RgpFinalizerAggregatorSchema(BaseAggregatorSchema):
    """
    Aggregator schema for RGP finalizer expert.
    Selects the single best draft based on highest confidence, does NOT combine drafts.
    """
    polished_drafts: list[PolishedDraft] = Field(..., description="All polished drafts with confidence scores")
    selected_draft: str = Field(..., description="The single best polished draft selected as final response")
    selection_rationale: str = Field(..., description="Why this draft was selected over others")


class RgpCritiqueAggregatorSchema(BaseAggregatorSchema):
    """Aggregator schema for RGP critiquer expert."""
    score: float = Field(..., description="Quality score (0.0-1.0) for critique evaluation")
    concern_flags: list[str] = Field(..., description="List of serious concerns identified, empty list if none")
    alignment_assessment: str = Field(..., description="Assessment of response alignment with goals")
