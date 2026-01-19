from pydantic import Field
from .base import BaseAggregatorSchema


class CrpResearchAggregatorSchema(BaseAggregatorSchema):
    """Aggregator schema for CRP researcher expert."""
    key_sources: list[str] = Field(..., description="Most important sources synthesized from research")
    coverage_gaps: str = Field(..., description="Areas that may need additional research, or 'None identified' if complete")


class CrpSynthesisAggregatorSchema(BaseAggregatorSchema):
    """Aggregator schema for CRP synthesizer expert."""
    key_themes: list[str] = Field(..., description="Main themes identified in synthesis")


class CrpCritiqueAggregatorSchema(BaseAggregatorSchema):
    """Aggregator schema for CRP critiquer expert."""
    score: float = Field(..., description="Quality score (0.0-1.0) for critique evaluation")
    concern_flags: list[str] = Field(..., description="List of serious concerns identified, empty list if none")
    quality_assessment: str = Field(..., description="Overall quality assessment of the context")
