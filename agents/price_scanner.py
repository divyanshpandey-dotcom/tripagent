import anthropic
from search.web_search import search_batch
from models.schemas import TripQuery, PriceSnapshot, PriceDateRange

SYSTEM_PROMPT = """You are a flight and hotel price research agent. Given web search results about travel prices, extract structured pricing data.

You must return a JSON object with exactly these fields:
{
  "current_avg_flight": "average flight price as string with currency",
  "cheapest_dates": ["list of cheapest date ranges"],
  "most_expensive_dates": ["list of most expensive date ranges"],
  "price_range": "lowest - highest price string",
  "price_by_period": [
    {"date_range": "Apr 1-7", "avg_price": "$320", "label": "cheap|moderate|expensive"}
  ],
  "sources": ["source URLs"]
}

Be precise. Only include prices you found in the search results. Do not hallucinate prices."""


def build_queries(query: TripQuery) -> list[str]:
    origin = query.origin
    dest = query.destination
    month = query.travel_month
    year = query.travel_year
    return [
        f"flights {origin} to {dest} {month} {year} prices",
        f"cheap flights {origin} {dest} {month} {year} price comparison",
        f"{origin} to {dest} flight price calendar {month} {year}",
        f"hotels in {dest} {month} {year} prices per night",
    ]


def run(query: TripQuery) -> tuple[str, list[str]]:
    """Run price scanner searches and return raw context + source URLs for orchestrator."""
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
