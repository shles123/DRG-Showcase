from pydantic import BaseModel, Field


class SubskillSchema(BaseModel):
    """Schema for a subskill selected by the planner."""
    skill_name: str = Field(..., description="Name of the chosen skill")
    justification: str = Field(..., description="A concise directive explaining exactly what information gap or analytical insight the Executor must uncover using this subskill.")


class StrategicPlannerSchema(BaseModel):
    """Schema for the planner node output."""
    selected_subskills: list[SubskillSchema]
