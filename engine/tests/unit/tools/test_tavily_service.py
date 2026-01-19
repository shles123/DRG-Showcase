"""
Tests for TavilyService parallel search + single extract functionality.
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from tools.tavily_service import (
    TavilyService,
    ResearchResult,
    SearchSnippet,
    format_research_context
)


@pytest.fixture
def mock_tavily_client():
    """Mock the Tavily client."""
    with patch("tools.tavily_service.TavilyClient") as mock_class:
        mock_instance = MagicMock()
        mock_class.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def sample_search_response():
    """Sample Tavily search response."""
    return {
        "results": [
            {
                "title": "Result 1",
                "url": "https://example.com/1",
                "content": "Content for result 1",
                "score": 0.95
            },
            {
                "title": "Result 2",
                "url": "https://example.com/2",
                "content": "Content for result 2",
                "score": 0.85
            },
            {
                "title": "Result 3",
                "url": "https://example.com/3",
                "content": "Content for result 3",
                "score": 0.75
            }
        ]
    }


@pytest.fixture
def sample_extract_response():
    """Sample Tavily extract response."""
    return {
        "results": [
            {
                "raw_content": "This is the detailed extracted content from the webpage."
            }
        ]
    }


class TestTavilyService:
    """Tests for TavilyService class."""
    
    @pytest.mark.asyncio
    async def test_parallel_research_parallel_extract(
        self, mock_tavily_client, sample_search_response, sample_extract_response
    ):
        """Test that parallel research does multiple searches and extracts (one per query)."""
        mock_tavily_client.search.return_value = sample_search_response
        mock_tavily_client.extract.return_value = sample_extract_response
        
        service = TavilyService()
        queries = ["query 1", "query 2", "query 3"]
        result = await service.parallel_research(queries)
        
        # Should have combined snippets from all 3 searches (3 results each = 9 total)
        assert len(result.all_snippets) == 9
        
        # Should have extracted from best URL for each query (3 extract calls)
        assert mock_tavily_client.extract.call_count == 3
        assert len(result.extracted_contents) == 3
        assert result.extracted_contents[0] == "This is the detailed extracted content from the webpage."
        
        # Best URL should be from highest score result
        assert len(result.extracted_urls) == 3
        assert result.extracted_urls[0] == "https://example.com/1"
    
    @pytest.mark.asyncio
    async def test_parallel_research_empty_results(self, mock_tavily_client):
        """Test handling of empty search results."""
        mock_tavily_client.search.return_value = {"results": []}
        
        service = TavilyService()
        result = await service.parallel_research(["no results query"])
        
        assert len(result.all_snippets) == 0
        assert result.extracted_contents == []
        assert result.extracted_urls == []
        # No extract should be called
        mock_tavily_client.extract.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_parallel_research_extract_fails(
        self, mock_tavily_client, sample_search_response
    ):
        """Test graceful handling when extract fails."""
        mock_tavily_client.search.return_value = sample_search_response
        mock_tavily_client.extract.side_effect = Exception("Extract API error")
        
        service = TavilyService()
        result = await service.parallel_research(["test query"])
        
        # Search results should still be present
        assert len(result.all_snippets) == 3
        # Extract should gracefully fail (empty list since none succeeded)
        assert result.extracted_contents == []
    
    @pytest.mark.asyncio
    async def test_parallel_research_queries_stored(
        self, mock_tavily_client, sample_search_response, sample_extract_response
    ):
        """Test that queries are stored in result."""
        mock_tavily_client.search.return_value = sample_search_response
        mock_tavily_client.extract.return_value = sample_extract_response
        
        service = TavilyService()
        queries = ["query 1", "query 2"]
        result = await service.parallel_research(queries)
        
        assert result.queries == queries


class TestFormatResearchContext:
    """Tests for format_research_context helper."""
    
    def test_format_with_extract(self):
        """Test formatting result with extract."""
        result = ResearchResult(
            queries=["test query"],
            all_snippets=[
                SearchSnippet(title="Title 1", url="https://a.com", content="Content A", score=0.9)
            ],
            extracted_contents=["Detailed content here"],
            extracted_urls=["https://a.com"]
        )
        
        formatted = format_research_context(result)
        
        assert "Title 1" in formatted
        assert "Content A" in formatted
        assert "Detailed Extractions" in formatted
        assert "Detailed content here" in formatted
    
    def test_format_deduplicates_urls(self):
        """Test that duplicate URLs are filtered."""
        result = ResearchResult(
            queries=["q1", "q2"],
            all_snippets=[
                SearchSnippet(title="Title 1", url="https://a.com", content="Content 1", score=0.9),
                SearchSnippet(title="Title 1 Dup", url="https://a.com", content="Content 1 Dup", score=0.8),
            ],
            extracted_contents=[],
            extracted_urls=[]
        )
        
        formatted = format_research_context(result)
        
        # Should only have Title 1 once, not the duplicate
        assert formatted.count("https://a.com") == 1
    
    def test_format_empty_results(self):
        """Test formatting empty results."""
        result = ResearchResult(
            queries=[],
            all_snippets=[],
            extracted_contents=[],
            extracted_urls=[]
        )
        
        formatted = format_research_context(result)
        assert "Search Results:" in formatted
