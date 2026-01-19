from pydantic import BaseModel, Field


class DraftCompositionSchema(BaseModel):
    """Schema for RGP generator executor output."""
    skill_name: str = Field(..., description="Name of the skill used for draft generation")
    draft_content: str = Field(..., description="The generated potential draft social media response to the input text")
    feedback: str = Field(..., description="Feedback or notes on the draft content")


class FinalPolishSchema(BaseModel):
    """Schema for RGP finalizer executor output."""
    skill_name: str = Field(..., description="Name of the skill used for draft finalization")
    finalized_draft: str = Field(..., description="The polished draft social media response to the input text")


class CritiqueResponseSchema(BaseModel):
    """Schema for RGP critiquer executor output."""
    skill_name: str = Field(..., description="Name of the skill used for draft critique")
    critique_analysis: str = Field(..., description="Critique or evaluation of the draft content")
    threshold: float = Field(..., description="Threshold value based on the critique analysis")
    concern_flag: bool = Field(..., description="Flag indicating whether the critique identified a serious concern")
