"""
TavilyService: Async service for parallel search + deduplicated extract.

Flow:
1. Run N searches in parallel (each returns up to TAVILY_MAX_RESULTS snippets)
2. For each query, select top K URLs (deduplicating across queries)
3. Extract all unique URLs in parallel (no duplicate extractions)
"""
import asyncio
from dataclasses import dataclass, field
from typing import List, Optional, Dict
from tavily import TavilyClient

from core import TAVILY_API_KEY
from core.constants import TAVILY_SEARCH_DEPTH, TAVILY_MAX_RESULTS, TAVILY_EXTRACTS_PER_QUERY
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SearchSnippet:
    """A single search result snippet."""
    title: str
    url: str
    content: str
    score: float = 0.0  # Tavily relevance score
    query: str = ""  # The query that produced this snippet


@dataclass
class ResearchResult:
    """Combined results from all queries with parallel extracts."""
    queries: List[str]
    all_snippets: List[SearchSnippet] = field(default_factory=list)
    extracted_contents: List[str] = field(default_factory=list)
    extracted_urls: List[str] = field(default_factory=list)


class TavilyService:
    """
    Async Tavily service with two-phase parallel flow and URL deduplication.

    Flow:
    1. Phase 1: Run all searches in parallel
    2. Phase 2: Select top K URLs per query, deduplicate globally
    3. Phase 3: Extract all unique URLs in parallel
    """

    def __init__(self, extracts_per_query: int = TAVILY_EXTRACTS_PER_QUERY):
        self.client = TavilyClient(api_key=TAVILY_API_KEY)
        self.extracts_per_query = extracts_per_query

    async def _search_single(self, query: str) -> List[SearchSnippet]:
        """Execute a single search query, return snippets."""
        loop = asyncio.get_event_loop()

        try:
            search_response = await loop.run_in_executor(
                None,
                lambda: self.client.search(
                    query=query,
                    search_depth=TAVILY_SEARCH_DEPTH,
                    max_results=TAVILY_MAX_RESULTS
                )
            )

            snippets = []
            for r in search_response.get("results", []):
                snippets.append(SearchSnippet(
                    title=r.get("title", "No Title"),
                    url=r.get("url", ""),
                    content=r.get("content", ""),
                    score=r.get("score", 0.0),
                    query=query
                ))
            return snippets

        except Exception as e:
            logger.warning(f"Search failed for query '{query}': {e}")
            return []

    async def _extract_url(self, url: str, max_chars: int = 4000) -> Optional[str]:
        """Extract detailed content from a single URL."""
        loop = asyncio.get_event_loop()

        try:
            extract_response = await loop.run_in_executor(
                None,
                lambda: self.client.extract(urls=[url])
            )

            if extract_response.get("results"):
                content = extract_response["results"][0].get("raw_content", "")
                if content and len(content) > max_chars:
                    content = content[:max_chars] + "..."
                return content

        except Exception as e:
            logger.warning(f"Extract failed for {url}: {e}")

        return None

    def _select_urls_for_extraction(
        self,
        snippets_by_query: Dict[str, List[SearchSnippet]]
    ) -> List[str]:
        """
        Select top K URLs per query, ensuring no duplicates across queries.

        Strategy:
        - Process queries in order
        - For each query, take top K URLs by score that haven't been selected yet
        - This ensures each URL is only extracted once

        Returns:
            List of unique URLs to extract
        """
        selected_urls = []
        seen_urls = set()

        for query, snippets in snippets_by_query.items():
            # Sort by score descending
            sorted_snippets = sorted(snippets, key=lambda s: s.score, reverse=True)

            # Take top K unique URLs for this query
            count = 0
            for snippet in sorted_snippets:
                if count >= self.extracts_per_query:
                    break
                if snippet.url and snippet.url not in seen_urls:
                    selected_urls.append(snippet.url)
                    seen_urls.add(snippet.url)
                    count += 1

            logger.debug(f"Query '{query[:50]}...' selected {count} URLs for extraction")

        return selected_urls

    async def parallel_research(self, queries: List[str]) -> ResearchResult:
        """
        Run two-phase parallel research with URL deduplication.

        Phase 1: Parallel searches
        Phase 2: Select unique URLs (top K per query, deduplicated)
        Phase 3: Parallel extractions

        Args:
            queries: List of search queries

        Returns:
            ResearchResult with all snippets + unique extractions
        """
        logger.debug(f"Starting parallel research: {len(queries)} queries, extracts_per_query={self.extracts_per_query}")

        # Phase 1: Run all searches in parallel
        search_tasks = [self._search_single(q) for q in queries]
        search_results = await asyncio.gather(*search_tasks)

        # Organize snippets by query
        snippets_by_query: Dict[str, List[SearchSnippet]] = {}
        all_snippets = []

        for query, snippets in zip(queries, search_results):
            snippets_by_query[query] = snippets
            all_snippets.extend(snippets)

        # Phase 2: Select unique URLs for extraction
        urls_to_extract = self._select_urls_for_extraction(snippets_by_query)

        # Phase 3: Extract all unique URLs in parallel
        if urls_to_extract:
            extract_tasks = [self._extract_url(url) for url in urls_to_extract]
            extract_results = await asyncio.gather(*extract_tasks)

            # Filter out failed extractions
            extracted_contents = []
            extracted_urls = []
            for url, content in zip(urls_to_extract, extract_results):
                if content:
                    extracted_contents.append(content)
                    extracted_urls.append(url)
        else:
            extracted_contents = []
            extracted_urls = []
            logger.warning("No URLs selected for extraction")

        # Single summary log for the entire operation
        logger.info(
            f"Tavily search complete: {len(queries)} queries → "
            f"{len(all_snippets)} snippets → {len(extracted_contents)}/{len(urls_to_extract)} extracts"
        )

        return ResearchResult(
            queries=queries,
            all_snippets=all_snippets,
            extracted_contents=extracted_contents,
            extracted_urls=extracted_urls
        )


def format_research_context(result: ResearchResult, max_total_chars: int = 0) -> str:
    """
    Format research results into a string context for LLM synthesis.

    Args:
        result: ResearchResult from parallel_research
        max_total_chars: Maximum total characters (0 = unlimited)

    Returns:
        Formatted string for LLM consumption
    """
    sections = []

    # Add all snippets grouped by unique results
    sections.append("## Search Results:\n")

    seen_urls = set()
    snippet_num = 1
    for snippet in result.all_snippets:
        # Skip duplicate URLs
        if snippet.url in seen_urls:
            continue
        seen_urls.add(snippet.url)

        sections.append(f"{snippet_num}. **{snippet.title}**")
        sections.append(f"   URL: {snippet.url}")
        sections.append(f"   {snippet.content}\n")
        snippet_num += 1

    # Add extracts
    if result.extracted_contents:
        sections.append("\n## Detailed Extractions:\n")
        for i, (url, content) in enumerate(zip(result.extracted_urls, result.extracted_contents), 1):
            sections.append(f"\n### Extract {i} (from {url}):\n")
            sections.append(content)
            sections.append("\n---")

    formatted = "\n".join(sections)

    # Apply max length if specified
    if max_total_chars > 0 and len(formatted) > max_total_chars:
        logger.warning(f"Research context truncated from {len(formatted)} to {max_total_chars} chars")
        formatted = formatted[:max_total_chars] + "\n\n[... content truncated due to length ...]"

    return formatted
