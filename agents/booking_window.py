from search.web_search import search_batch
from models.schemas import TripQuery


def build_queries(query: TripQuery) -> list[str]:
    origin = query.origin
    dest = query.destination
    return [
        f"best time to book flights to {dest} from {origin}",
        f"how far in advance to book {dest} hotels cheapest",
        f"airline sale patterns {origin} to Southeast Asia 2026",
        f"flight price trend weeks before departure {dest}",
    ]


def run(query: TripQuery) -> tuple[str, list[str]]:
    """Run booking window searches and return raw context + source URLs for orchestrator."""
    queries = build_queries(query)
    results = search_batch(queries, max_results=3)

    context_parts = []
    sources = []
    for q, hits in results.items():
        context_parts.append(f"\n--- Search: {q} ---")
        for hit in hits:
            context_parts.append(f"[{hit['title']}]({hit['url']})\n{hit['content']}")
            if hit["url"]:
                sources.append(hit["url"])

    context = "\n".join(context_parts)
    return context, list(set(sources))
