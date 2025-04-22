from pydantic import BaseModel, Field
from typing import Literal, List

######################## CONTEXT PARSERS ##############################
#######################################################################

class crs_supervisor_response(BaseModel):
    status: Literal['in_progress', 'context_ready']
    next: Literal['research_node', 'synthesize_node', 'Done']
    justification: str = Field(..., description="Justification for the next step in the process")

class research_response(BaseModel):
    identified_topics: list[str] = Field(..., description="List of key topics that require further research")
    research_findings: dict[str, str] = Field(..., description="Dictionary mapping each topic to its factual summary")
    sources: dict[str, str] = Field(..., description="Dictionary mapping each to topic to url of primary sources used for research")
    
class synthesize_response(BaseModel):
    underlying_message: str = Field(..., description="The core idea or main takeaway that the text is trying to communicate")
    socio_political: str = Field(..., description="The political, and social factors that shape the situation being discussed")
    motivating_narratives: str = Field(..., description="The persuasive framing used to evoke emotions or drive action")
    factual_accuracy: str = Field(..., description="Assess whether the claims made in the text are factually accurate")
    potential_bias: str = Field(..., description="Identify any potential bias in the text")
    historical_context: str = Field(..., description="Give a brief historical background related to the claims")
    current_events: str = Field(..., description="Related currented events the post refers too If at all")
    counterarguments: str = Field(..., description="Provide counterarguments to the main claims")

class critique_context_response(BaseModel):
    context_validity: str = Field(..., description="Determine whether the context is factually accurate and correctly represents the input text")
    context_relevance: str = Field(..., description="Evaluate if the generated context is actually relevant to the input text and provides meaningful analysis")
    missing_information: str = Field(..., description="Identifies any important details or new information that should be considered but are missing from the provided context")
    threshold: float = Field(..., description="based on context_validity, context_relevance and missing_information prove a float value in the range [0,1] representing how well the context meets these criteria")

######################## PSYCHCOLOGICAL PARSERS ########################
########################################################################

class pdms_supervisor_response(BaseModel):
    status: Literal['in_progress', 'classification_ready']
    next: Literal['stage_classifier', 'Done']
    justification: str = Field(..., description="Justification for the next step in the process")

class stage_classifier_response(BaseModel):
    stage: Literal['1.0 Sensing', '1.5 Meta‑sensing', '2.0 Thinking', '2.5 Meta‑thinking', '3.0 Cognition', '3.5 Metacognition', '4.0 Awareness of Metacognition', '4.5 Met‑Awareness + focus', '5.0 Construct Aware', '5.5 Transpersonal', '6.0 Universal', '6.5 Illumined']
    justification: str = Field(..., description="Justification for the assigned stage")

class nudge_recommendation_response(BaseModel):
    nudge_archetype: List[
        Literal[
            "Shared Experience", 
            "Reframe Question", 
            "Empathic Reflection", 
            "Alternative Perspective", 
            "Concrete Action", 
            "Gentle Inquiry", 
            "Perspective Invitation", 
            "Concrete Solution"
        ]
    ] = Field(..., description="One or more nudge archetypes best suited for the individual's psychological developement stage")
    justification: str = Field(..., description="Justification for chosen nudge's and its relevance to the individual's stage")

class critique_psych_dev_response(BaseModel):
    mapping_accuracy: str = Field(..., description="How well the STAGES label matches the evidence in context")
    classification_confidence: float = Field(..., ge=0.0, le=1.0, description="Model’s confidence (0–1) in the chosen stage")
    nudge_relevance: str = Field(..., description="Degree to which the nudge addresses the identified stage")
    nudge_actionability: str = Field(..., description="Whether the nudge is concrete and easy to enact")
    nudge_confidence: float = Field(..., ge=0.0, le=1.0, description="Model’s confidence (0–1) in the proposed nudge")

########################### RESPONSE PARSRER ###########################
########################################################################

# class PsychologicalMappingResponse(BaseModel):
#     cognitive_distortion: str = Field(..., description="Does the text engage in binary thinking or nuanced reasoning")
#     emotional_tone: str = Field(..., description="Is the response emotionally reactive, balanced, or detached")
#     perspective_taking: str = Field(..., description="Does the author consider multiple viewpoints, or is it a single-frame narrative")
#     stages: str = Field(..., description="Based on the inputText, critque and psychological analysis classify where the individual falls within the STAGES model for psychological developement")

# class ResponseResponse(BaseModel):
#     response: str

# class CtitiqueResponseResponse(BaseModel):
#     style_match: str = Field(..., description="Does the response match a human written social media comment")
#     engagement: str = Field(..., description="How engaging is the response? varality potential")
#     fact_checking: str = Field(..., description="Does the response include factual claims that can be verified by a reliable source")
#     threshold: float = Field(..., description="Based on style_match, engagment and fact_checking, provide a float value in the range [0,1]  representing how well the response meets these criteria")

