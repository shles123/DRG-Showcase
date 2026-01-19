from pydantic import Field
from .base import BaseAggregatorSchema


class PdmpClassifierAggregatorSchema(BaseAggregatorSchema):
    """Aggregator schema for PDMP classifier expert."""
    consensus_stage: str = Field(..., description="Agreed developmental stage label from all subskills")
    confidence_level: str = Field(..., description="High/Medium/Low confidence in classification")


class PdmpNudgeAggregatorSchema(BaseAggregatorSchema):
    """Aggregator schema for PDMP nudger expert."""
    recommended_approach: str = Field(..., description="Primary recommended nudge strategy")
    target_shifts: list[str] = Field(..., description="List of target psychological shifts")


class PdmpCritiqueAggregatorSchema(BaseAggregatorSchema):
    """Aggregator schema for PDMP critiquer expert."""
    score: float = Field(..., description="Quality score (0.0-1.0) for critique evaluation")
    concern_flags: list[str] = Field(..., description="List of serious concerns identified, empty list if none")
    effectiveness_rating: str = Field(..., description="Rating of nudge effectiveness")
