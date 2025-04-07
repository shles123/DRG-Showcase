from langchain.output_parsers import PydanticOutputParser
from .response_types import (
    context_response,
    crs_supervisor_response,
    research_response
)

crs_supervisor_parser = PydanticOutputParser(pydantic_object=crs_supervisor_response)
context_parser = PydanticOutputParser(pydantic_object=context_response)
research_parser = PydanticOutputParser(pydantic_object=research_response)