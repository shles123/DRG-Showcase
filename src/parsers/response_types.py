from pydantic import BaseModel, Field
from typing import Literal, List, Optional

class CrsSupervisorResponse(BaseModel):
    next: Literal['research', 'synthesize', 'Done']
    justification: str = Field(..., description="Justification for the next step in the process")

class PdmsSupervisorResponse(BaseModel):
    status: Literal['in_progress', 'classification_ready']
    next: Literal['stage_classifier', 'Done']
    justification: str = Field(..., description="Justification for the next step in the process")

class RdsSupervisorResponse(BaseModel):
    status: Literal['in_progress', 'response_ready']
    next: Literal['draft_generator', 'Done']
    justification: str = Field(..., description="Justification for the next step in the process")

class SubSkillResponse(BaseModel):
    subskill: str
    justification: str = Field(..., description="Justification for the chosen subskill and its relevance to the current context")

class PlannerResponse(BaseModel):
    selected_subskills: List[SubSkillResponse] = Field(..., description="List of subskills to apply in this order")


class ResearchFinding(BaseModel):
    title: str
    summary: str
    sources: Optional[List[str]] = None

class ResearchSkillOutput(BaseModel):
    skill_name: str
    findings: List[ResearchFinding]
    conclusion: Optional[str] = None

######################## CONTEXT PARSERS ##############################
#######################################################################

# class CrsSupervisorResponse(BaseModel):
#     next: Literal['research', 'synthesize_node', 'Done']
#     justification: str = Field(..., description="Justification for the next step in the process")

class ResearchResponse(BaseModel):
    identified_topics: list[str] = Field(..., description="List of key topics that require further research")
    research_findings: dict[str, str] = Field(..., description="Dictionary mapping each topic to its factual summary")
    sources: dict[str, str] = Field(..., description="Dictionary mapping each to topic to url of primary sources used for research")

class SynthesizeResponse(BaseModel):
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

######################## PSYCHCOLOGICAL PARSERS ########################
########################################################################

# class PdmsSupervisorResponse(BaseModel):
#     status: Literal['in_progress', 'classification_ready']
#     next: Literal['stage_classifier_node', 'Done']
#     justification: str = Field(..., description="Justification for the next step in the process")

Stage = Literal[
    '1.0 Sensing', '1.5 Meta‑sensing', 
    '2.0 Thinking', '2.5 Meta‑thinking', 
    '3.0 Cognition', '3.5 Metacognition', 
    '4.0 Awareness of Metacognition', '4.5 Met‑Awareness + focus', 
    '5.0 Construct Aware', '5.5 Transpersonal', 
    '6.0 Universal', '6.5 Illumined'
]

class StageClassifierResponse(BaseModel):
    stage: Stage = Field(..., description="The psychological development stage assigned to the text")
    pull: List[Stage] = Field(default_factory=list, description="A list of stages with a maximum of 2 items")
    emotional_tone: str = Field(..., description="The emotional tone of the text for example but not limited too -- (positive, angry, dysregulated, sad, happy, etc)")
    justification: str = Field(..., description="Justification for the assigned stage")

class NudgeRecommendationResponse(BaseModel):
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
    #change to reason instead of justification
    justification: str = Field(..., description="Justification for chosen nudge's and its relevance to the individual's stage")

class CritiquePsychDevResponse(BaseModel):
    mapping_accuracy: str = Field(..., description="How well the STAGES label matches the evidence in context")
    classification_confidence: float = Field(..., description="Model’s confidence (0–1) in the chosen stage")
    nudge_relevance: str = Field(..., description="Degree to which the nudge addresses the identified stage")
    nudge_actionability: str = Field(..., description="Whether the nudge is concrete and easy to enact")
    nudge_confidence: float = Field(..., description="Model’s confidence (0–1) in the proposed nudge")

########################### RESPONSE PARSRER ###########################
########################################################################

# class RdsSupervisorResponse(BaseModel):
    # status: Literal['in_progress', 'response_ready']
    # next: Literal['draft_generator_node', 'Done']
    # justification: str = Field(..., description="Justification for the next step in the process")

class DraftGeneratorResponse(BaseModel):
    response: str

class CritiqueDraftResponse(BaseModel):
    style_match: str = Field(..., description="Does the response match a human written social media comment")
    archetype_match: str = Field(..., description="Does the response match the recommended archetype response")
    engagement: str = Field(..., description="How engaging is the response? varality potential")
    threshold: float = Field(..., description="Based on style_match, engagment and fact_checking, provide a float value in the range [0,1]  representing how well the response meets these criteria")

