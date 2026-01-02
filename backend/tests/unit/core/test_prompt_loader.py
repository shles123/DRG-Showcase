import os
import tempfile
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from core.prompt_loader import (
    load_few_shot_examples, 
    load_split_prompt, 
    load_prompt_string, 
    get_aggregator_template,
    load_markdown_with_frontmatter
)

# NOTE: We mock the BASE_PROMPTS constant or the Path operations to avoid reading real disk
@patch("core.prompt_loader.BASE_PROMPTS", new_callable=MagicMock)
def test_load_few_shot_examples_specific_exists(mock_base_prompts):
    """Test that tailored examples are loaded if they exist."""
    mock_specific_file = MagicMock()
    mock_specific_file.exists.return_value = True
    mock_specific_file.read_text.return_value = "Specific Content"
    
    # Mock directory traversal
    mock_base_prompts.__truediv__.return_value.__truediv__.return_value.__truediv__.return_value = mock_specific_file
    
    result = load_few_shot_examples("executor", "ctx_research")
    assert result == "Specific Content"

def test_load_markdown_with_frontmatter_pars():
    """Test full parsing with frontmatter and headers using the new library."""
    
    content = """---
description: "A test prompt"
model: "gemini-pro"
---
# Context
This is the context.

# Instructions
Do the thing.
    """
    
    with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix=".md") as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)
        
    try:
        data = load_markdown_with_frontmatter(tmp_path)
        
        assert data['description'] == "A test prompt"
        assert data['model'] == "gemini-pro"
        assert "This is the context" in data['content']
        # Check custom header parsing logic
        assert data['context'] == "This is the context."
        assert data['instructions'] == "Do the thing."
        
    finally:
        os.remove(tmp_path)

def test_load_markdown_no_frontmatter():
    """Test parsing a file with no YAML frontmatter."""
    content = """# Objective
Just a raw markdown file.
"""
    with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix=".md") as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)
        
    try:
        data = load_markdown_with_frontmatter(tmp_path)
        
        # Should rely on fallback/empty metadata
        assert data.get('content').strip() == content.strip()
        assert data['objective'] == "Just a raw markdown file."
        
    finally:
        os.remove(tmp_path)

@patch("core.prompt_loader.BASE_PROMPTS", new_callable=MagicMock)
def test_load_prompt_string_file_not_found(mock_base_prompts):
    """Test that loading a non-existent prompt raises an error."""
    mock_file = MagicMock()
    mock_file.read_text.side_effect = FileNotFoundError("File not found")
    mock_base_prompts.__truediv__.return_value = mock_file
    
    with pytest.raises(FileNotFoundError):
        load_prompt_string("non_existent.txt")

@patch("core.prompt_loader.load_template")
@patch("core.prompt_loader.format_template_variables")
@patch("core.prompt_loader.split_formatted_template")
def test_load_split_prompt(mock_split, mock_format, mock_load):
    """Test that load_split_prompt correctly orchestrates loading, formatting and splitting."""
    
    # Setup mocks
    mock_load.return_value = "Raw Template"
    mock_format.return_value = "Formatted Template"
    mock_split.return_value = ("System Prompt", "User Prompt")
    
    variables = {"key": "value"}
    result = load_split_prompt("test_prompt.txt", variables)
    
    # Assert
    mock_load.assert_called_once_with("test_prompt.txt")
    mock_format.assert_called_once_with("Raw Template", variables)
    mock_split.assert_called_once_with("Formatted Template")
    
    assert result == ("System Prompt", "User Prompt")

@patch("core.prompt_loader.get_canonical_template")
def test_get_aggregator_template(mock_canonical):
    """Test that aggregator template correctly extracts specific fields."""
    # Setup mock return data
    mock_canonical.return_value = {
        "aggregator_task": "Task A",
        "aggregator_output": "Output B",
        "other_field": "Ignored"
    }
    
    result = get_aggregator_template("test_node")
    
    assert result["task_description"] == "Task A"
    assert result["output_format"] == "Output B"
    assert "other_field" not in result

@patch("core.prompt_loader.get_canonical_template")
def test_get_aggregator_template_defaults(mock_canonical):
    """Test defaults when specific keys are missing."""
    mock_canonical.return_value = {} # Empty template
    
    result = get_aggregator_template("test_node")
    
    assert "Aggregate outputs for test_node" in result["task_description"]
    assert "comprehensive summary" in result["output_format"]
