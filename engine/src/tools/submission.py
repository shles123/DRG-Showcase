from typing import Type
from pydantic import BaseModel
from langchain_core.tools import StructuredTool

def create_submission_tool(schema_class: Type[BaseModel]) -> StructuredTool:
    """
    Creates a tool that allows the agent to submit its final report
    conforming to the provided Pydantic schema.
    """
    def submit_report(**kwargs):
        """Submit the final report with the extracted information."""
        return kwargs

    return StructuredTool.from_function(
        func=submit_report,
        name="Submit_Final_Report",
        description="Submit the final answer formatted according to the required schema.",
        args_schema=schema_class
    )
