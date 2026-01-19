"""Research orchestrator schemas."""
from typing import List
from pydantic import BaseModel, Field

from core.constants import RESEARCH_NUM_QUERIES


class SearchQueries(BaseModel):
    """Schema for LLM-generated search queries."""
    queries: List[str] = Field(
        description=f"List of exactly {RESEARCH_NUM_QUERIES} focused search queries to research the topic",
        min_length=1,
        max_length=RESEARCH_NUM_QUERIES
    )
    reasoning: str = Field(
        description="Brief explanation of why these queries were chosen"
    )
