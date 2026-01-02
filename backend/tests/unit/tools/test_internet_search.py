
import pytest
from unittest.mock import patch, MagicMock
from tools.internet_search import tavily_tool
from core.constants import TAVILY_SEARCH_DEPTH, TAVILY_MAX_RESULTS

@patch("tools.internet_search.client")
def test_tavily_tool_formatting(mock_client):
    """Test that search results are formatted into a readable string."""
    
    # Mock the return value of client.search()
    mock_client.search.return_value = {
        "results": [
            {
                "title": "Quantum Computing",
                "url": "http://example.com/qc",
                "content": "A qubit is the basic unit."
            },
            {
                "title": "Learn AI",
                "url": "http://example.com/ai",
                # Missing content key check
                "content": "AI is great."
            }
        ]
    }
    
    # Run the tool
    result = tavily_tool.run("test query")
    
    # Verify formatting
    assert "Title: Quantum Computing" in result
    assert "URL: http://example.com/qc" in result
    assert "Snippet: A qubit is the basic unit." in result
    assert "Title: Learn AI" in result
    

    # Verify client call parameters
    mock_client.search.assert_called_with(
        query="test query", 
        search_depth=TAVILY_SEARCH_DEPTH, 
        max_results=TAVILY_MAX_RESULTS
    )

@patch("tools.internet_search.client")
def test_tavily_tool_empty_results(mock_client):
    """Test handling of empty results."""
    
    mock_client.search.return_value = {"results": []}
    
    result = tavily_tool.run("no results query")
    
    assert result == "" # join of empty list is empty string

@patch("tools.internet_search.client")
def test_tavily_tool_missing_fields(mock_client):
    """Test robustness against missing dictionary keys."""
    
    mock_client.search.return_value = {
        "results": [
            {
                # No Title, No URL
                "content": "Just content"
            }
        ]
    }
    
    result = tavily_tool.run("partial data")
    
    assert "Title: No Title" in result
    assert "Snippet: Just content" in result
