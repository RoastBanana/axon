import os

from langchain_core.tools import tool
from tavily import TavilyClient


def _get_client() -> TavilyClient:
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise ValueError("TAVILY_API_KEY is not set")
    return TavilyClient(api_key=api_key)


@tool(
    description="Search the web for up-to-date information and return summarized results with URLs."
)
def web_search(query: str) -> str:
    try:
        client = _get_client()
        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=5,
            include_answer=True,
            include_raw_content=False,
        )

        parts = []
        answer = response.get("answer")
        if answer:
            parts.append(f"Answer:\n{answer}")

        results = response.get("results", [])
        if not results:
            return "No web results found."

        formatted = []
        for i, item in enumerate(results, 1):
            title = item.get("title", "Untitled")
            url = item.get("url", "")
            content = item.get("content", "")
            formatted.append(f"[{i}] {title}\nURL: {url}\n{content}")

        parts.append("\n\n".join(formatted))
        return "\n\n".join(parts)
    except Exception as e:
        return f"Error: {e}"
