from tavily import TavilyClient
from langchain_core.tools import tool
from config import TAVILY_API_KEY

client = TavilyClient(api_key=TAVILY_API_KEY)

@tool
def tavily_tool(query: str) -> str:
    """Use this to search the internet and get up-to-date and factual information"""
    results = client.search(query=query, search_depth="advanced", max_results=3)
    return "\n\n".join([r["content"] for r in results["results"]])
