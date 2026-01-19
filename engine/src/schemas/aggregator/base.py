from pydantic import BaseModel, Field


class BaseAggregatorSchema(BaseModel):
    """Base aggregator schema with common fields for all expert aggregations."""
    summary: str = Field(..., description="Comprehensive synthesis of all subskill outputs.")
