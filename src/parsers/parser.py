from langchain.output_parsers import PydanticOutputParser
from graph.types import (
    State, 
    ContextResponse, 
    CritiqueContextResponse, 
    PsychologicalMappingResponse, 
    ResponseResponse,
    CtitiqueResponseResponse
)

context_parser = PydanticOutputParser(pydantic_object=ContextResponse)
critique_context_parser = PydanticOutputParser(pydantic_object=CritiqueContextResponse)
psych_map_parser = PydanticOutputParser(pydantic_object=PsychologicalMappingResponse)
response_parser = PydanticOutputParser(pydantic_object=ResponseResponse)
critique_response_parser = PydanticOutputParser(pydantic_object=CtitiqueResponseResponse)