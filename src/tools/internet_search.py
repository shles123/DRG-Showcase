from tavily import TavilyClient
from langchain_core.tools import tool
from core import TAVILY_API_KEY
from core.constants import TAVILY_SEARCH_DEPTH, TAVILY_MAX_RESULTS

client = TavilyClient(api_key=TAVILY_API_KEY)

@tool
def tavily_tool(query: str) -> str:
    """Search the internet and return titles, URLs, and snippets for the top results."""
    
    results = client.search(
        query=query, 
        search_depth=TAVILY_SEARCH_DEPTH, 
        max_results=TAVILY_MAX_RESULTS
    )
    formatted = []
    for r in results["results"]:
        title = r.get("title", "No Title")
        url = r.get("url", "")
        content = r.get("content", "")
        formatted.append(f"Title: {title}\nURL: {url}\nSnippet: {content}")
    return "\n\n".join(formatted)
