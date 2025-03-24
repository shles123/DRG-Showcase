from typing import TypedDict
from pydantic import BaseModel, Field

class State(TypedDict):
    input_text: str
    context: dict
    critique_context: dict
    psych_stage: dict
    response: str
    critique_response: dict
    
class ContextResponse(BaseModel):
    underlying_message: str = Field(..., description="The core idea or main takeaway that the text is trying to communicate")
    socio_political: str = Field(..., description="The political, and social factors that shape the situation being discussed")
    motivating_narratives: str = Field(..., description="The persuasive framing used to evoke emotions or drive action")
    factual_accuracy: str = Field(..., description="Assess whether the claims made in the text are factually accurate")
    potential_bias: str = Field(..., description="Identify any potential bias in the text")
    historical_context: str = Field(..., description="Give a brief historical background related to the claims")
    current_events: str = Field(..., description="Related currented events the post refers too If at all")
    counterarguments: str = Field(..., description="Provide counterarguments to the main claims")

class CritiqueContextResponse(BaseModel):
    context_validity: str = Field(..., description="Determine whether the context is factually accurate and correctly represents the input text")
    context_relevance: str = Field(..., description="Evaluate if the generated context is actually relevant to the input text and provides meaningful analysis")
    missing_information: str = Field(..., description="Identifies any important details or new information that should be considered but are missing from the provided context")
    threshold: float = Field(..., description="based on context_validity, context_relevance and missing_information prove a float value in the range [0,1] representing how well the context meets these criteria")

class PsychologicalMappingResponse(BaseModel):
    cognitive_distortion: str = Field(..., description="Does the text engage in binary thinking or nuanced reasoning")
    emotional_tone: str = Field(..., description="Is the response emotionally reactive, balanced, or detached")
    perspective_taking: str = Field(..., description="Does the author consider multiple viewpoints, or is it a single-frame narrative")
    stages: str = Field(..., description="Based on the inputText, critque and psychological analysis classify where the individual falls within the STAGES model for psychological developement")

class ResponseResponse(BaseModel):
    response: str

class CtitiqueResponseResponse(BaseModel):
    style_match: str = Field(..., description="Does the response match a human written social media comment")
    engagement: str = Field(..., description="How engaging is the response? varality potential")
    fact_checking: str = Field(..., description="Does the response include factual claims that can be verified by a reliable source")
    threshold: float = Field(..., description="Based on style_match, engagment and fact_checking, provide a float value in the range [0,1]  representing how well the response meets these criteria")


    