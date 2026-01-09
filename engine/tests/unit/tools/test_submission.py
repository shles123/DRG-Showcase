
import pytest
from pydantic import BaseModel, Field, ValidationError
from tools.submission import create_submission_tool

class MockOutputSchema(BaseModel):
    summary: str = Field(description="The summary")
    score: int = Field(description="The score")

def test_create_submission_tool_metadata():
    """Verify tool name and description."""
    tool = create_submission_tool(MockOutputSchema)
    
    assert tool.name == "Submit_Final_Report"
    assert tool.args_schema == MockOutputSchema

def test_submission_tool_execution():
    """Verify the tool simply correctly returns/echoes its input."""
    tool = create_submission_tool(MockOutputSchema)
    
    args = {"summary": "Great Report", "score": 95}
    result = tool.run(args)
    
    assert result == args

def test_submission_tool_validation_error():
    """Verify the tool raises an error when receiving invalid data types."""
    tool = create_submission_tool(MockOutputSchema)
    invalid_args = {"summary": "Great Report", "score": "not_an_int"}
    
    with pytest.raises(ValidationError):
        tool.run(invalid_args)

def test_submission_tool_missing_fields():
    """Verify the tool raises an error when required fields are missing."""
    tool = create_submission_tool(MockOutputSchema)
    incomplete_args = {"summary": "Only a summary"}
    
    with pytest.raises(ValidationError):
        tool.run(incomplete_args)