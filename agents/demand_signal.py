from search.web_search import search_batch
from models.schemas import TripQuery


def build_queries(query: TripQuery) -> list[str]:
    dest = query.destination
    month = query.travel_month
    year = query.travel_year
    return [
        f"{dest} {month} {year} events festivals holidays",
        f"{dest} peak season months tourist crowds",
        f"India school holidays {month} {year}",
        f"{dest} weather {month} best time to visit",
    ]


def run(query: TripQuery) -> tuple[str, list[str]]:
    """Run demand signal searches and return raw context + source URLs for orchestrator."""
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
