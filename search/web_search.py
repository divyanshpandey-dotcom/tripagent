import os
from tavily import TavilyClient
from dotenv import load_dotenv

load_dotenv()

_client = None


def _get_client() -> TavilyClient:
    global _client
    if _client is None:
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            raise ValueError("TAVILY_API_KEY not set in environment")
        _client = TavilyClient(api_key=api_key)
    return _client


def search(query: str, max_results: int = 5, search_depth: str = "basic") -> list[dict]:
    """Search the web and return structured results.

    Args:
        query: Search query string
        max_results: Number of results to return (default 5)
        search_depth: "basic" (fast) or "advanced" (thorough, costs 2 credits)

    Returns:
        List of dicts with keys: title, url, content, score
    """
    client = _get_client()
    response = client.search(
        query=query,
        max_results=max_results,
        search_depth=search_depth,
    )
    return [
        {
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "content": r.get("content", ""),
            "score": r.get("score", 0.0),
        }
        for r in response.get("results", [])
    ]


def search_batch(queries: list[str], max_results: int = 3) -> dict[str, list[dict]]:
    """Run multiple searches and return results keyed by query."""
    results = {}
    for q in queries:
        results[q] = search(q, max_results=max_results)
    return results
