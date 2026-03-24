import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import anthropic
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents import price_scanner, demand_signal, booking_window
from models.schemas import TripQuery, PredictionResult

load_dotenv()

ORCHESTRATOR_PROMPT = """You are a travel booking advisor. You have been given research from 3 agents:
1. PRICE SCANNER — current flight/hotel prices for the route
2. DEMAND SIGNALS — festivals, holidays, peak seasons, weather
3. BOOKING WINDOW — optimal advance booking patterns and trends

Based on ALL this research, produce a JSON prediction with exactly this structure:
{
  "route": "ORIGIN -> DESTINATION",
  "travel_month": "Month Year",
  "price_snapshot": {
    "current_avg_flight": "price with currency",
    "cheapest_dates": ["date range 1", "date range 2"],
    "most_expensive_dates": ["date range 1"],
    "price_range": "lowest - highest",
    "price_by_period": [
      {"date_range": "Apr 1-7", "avg_price": "$320", "label": "cheap"},
      {"date_range": "Apr 8-14", "avg_price": "$480", "label": "expensive"},
      {"date_range": "Apr 15-21", "avg_price": "$350", "label": "moderate"},
      {"date_range": "Apr 22-30", "avg_price": "$310", "label": "cheap"}
    ],
    "sources": ["url1", "url2"]
  },
  "demand_signals": [
    {"event": "Festival Name", "date": "Apr 12", "impact": "description of price impact", "severity": "high"}
  ],
  "booking_recommendations": [
    {"category": "flights", "action": "Book now / Wait until date", "reason": "why", "confidence": "high"},
    {"category": "hotels", "action": "Book now / Wait until date", "reason": "why", "confidence": "medium"}
  ],
  "booking_links": [
    {"platform": "Platform Name", "url": "direct booking URL from search results", "price": "price found", "label": "cheapest"},
    {"platform": "Platform Name", "url": "direct booking URL", "price": "price found", "label": "best value"}
  ],
  "best_travel_dates": "specific date range",
  "avoid_dates": "specific dates and why",
  "estimated_savings": "X% vs booking last minute",
  "summary": "2-3 sentence human-readable recommendation",
  "sources": ["all unique source URLs"]
}

RULES:
- Only use information from the research provided. Do not hallucinate prices or dates.
- If information is missing or unclear, say so in the relevant field.
- Every price must be traceable to a source.
- Be specific with dates and prices — avoid vague statements.
- The summary should be actionable — tell the user exactly what to do and when.
- For booking_links: extract ACTUAL booking URLs from the search results (e.g. skyscanner, trip.com, makemytrip, ixigo links). Include the cheapest option found. Label as "cheapest", "best value", or "flexible"."""


def parse_query(user_input: str) -> TripQuery:
    """Use Claude to parse natural language into structured TripQuery."""
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=300,
        messages=[{"role": "user", "content": user_input}],
        system="""Extract travel details from the user's message. Return JSON only:
{"origin": "city", "destination": "city", "travel_month": "Month", "travel_year": 2026, "budget": null, "trip_duration_days": null}
Fill in what you can. Use null for missing fields. Return ONLY the JSON, no other text.""",
    )
    data = json.loads(response.content[0].text)
    return TripQuery(**data)


def run(query: TripQuery) -> PredictionResult:
    """Run all 3 research agents in parallel, then consolidate with Claude."""
    # Run agents in parallel
    with ThreadPoolExecutor(max_workers=3) as executor:
        price_future = executor.submit(price_scanner.run, query)
        demand_future = executor.submit(demand_signal.run, query)
        booking_future = executor.submit(booking_window.run, query)

    price_context, price_sources = price_future.result()
    demand_context, demand_sources = demand_future.result()
    booking_context, booking_sources = booking_future.result()

    all_sources = list(set(price_sources + demand_sources + booking_sources))

    # Consolidate with Claude
    research = f"""## PRICE SCANNER RESEARCH
{price_context}

## DEMAND SIGNAL RESEARCH
{demand_context}

## BOOKING WINDOW RESEARCH
{booking_context}

## ALL SOURCE URLS
{json.dumps(all_sources, indent=2)}"""

    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2000,
        system=ORCHESTRATOR_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Route: {query.origin} to {query.destination}\nTravel: {query.travel_month} {query.travel_year}\n\nResearch:\n{research}",
            }
        ],
    )

    result_text = response.content[0].text
    # Extract JSON from response (handle markdown code blocks)
    if "```" in result_text:
        result_text = result_text.split("```json")[-1].split("```")[0].strip()
        if not result_text:
            result_text = response.content[0].text.split("```")[-2].strip()

    data = json.loads(result_text)
    result = PredictionResult(**data)

    # Add fallback booking links if LLM didn't find enough
    if len(result.booking_links) < 3:
        result.booking_links.extend(_generate_fallback_links(query))
        # Deduplicate by platform
        seen = set()
        unique = []
        for link in result.booking_links:
            if link.platform not in seen:
                seen.add(link.platform)
                unique.append(link)
        result.booking_links = unique

    return result


def _generate_fallback_links(query: TripQuery) -> list:
    """Generate direct search URLs for major booking platforms."""
    from models.schemas import BookingLink
    from urllib.parse import quote

    origin = quote(query.origin)
    dest = quote(query.destination)
    month = query.travel_month
    year = query.travel_year

    links = [
        BookingLink(
            platform="Google Flights",
            url=f"https://www.google.com/travel/flights?q=flights+from+{origin}+to+{dest}+{month}+{year}",
            price="Compare prices",
            label="compare",
        ),
        BookingLink(
            platform="Skyscanner",
            url=f"https://www.skyscanner.co.in/transport/flights/{origin}/{dest}/?oym={year}{_month_num(month):02d}",
            price="Compare prices",
            label="compare",
        ),
        BookingLink(
            platform="MakeMyTrip",
            url=f"https://www.makemytrip.com/flight/search?fromCity={origin}&toCity={dest}",
            price="Compare prices",
            label="compare",
        ),
        BookingLink(
            platform="ixigo",
            url=f"https://www.ixigo.com/search/result/flight?from={origin}&to={dest}",
            price="Compare prices",
            label="compare",
        ),
    ]
    return links


def _month_num(month_name: str) -> int:
    import calendar
    months = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
    return months.get(month_name.lower(), 1)


def main():
    """CLI entry point."""
    if len(sys.argv) > 1:
        user_input = " ".join(sys.argv[1:])
    else:
        user_input = input("Enter your travel query: ")

    print(f"\nParsing query...")
    query = parse_query(user_input)
    print(f"Route: {query.origin} -> {query.destination}")
    print(f"Travel: {query.travel_month} {query.travel_year}")

    print(f"\nResearching prices, demand signals, and booking patterns...")
    print(f"(Running 3 agents in parallel)\n")

    result = run(query)

    print("=" * 60)
    print(f"BEST TIME TO BOOK: {result.route}")
    print(f"Travel Month: {result.travel_month}")
    print("=" * 60)

    print(f"\nPRICE SNAPSHOT")
    print(f"  Average flight: {result.price_snapshot.current_avg_flight}")
    print(f"  Price range: {result.price_snapshot.price_range}")
    print(f"  Cheapest dates: {', '.join(result.price_snapshot.cheapest_dates)}")
    print(f"  Most expensive: {', '.join(result.price_snapshot.most_expensive_dates)}")

    if result.price_snapshot.price_by_period:
        print(f"\n  Price by period:")
        for p in result.price_snapshot.price_by_period:
            marker = {"cheap": "🟢", "moderate": "🟡", "expensive": "🔴"}.get(p.label, "⚪")
            print(f"    {marker} {p.date_range}: {p.avg_price} ({p.label})")

    if result.demand_signals:
        print(f"\nDEMAND SIGNALS")
        for s in result.demand_signals:
            icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(s.severity, "⚪")
            print(f"  {icon} {s.event} ({s.date}) — {s.impact}")

    print(f"\nBOOKING RECOMMENDATIONS")
    for r in result.booking_recommendations:
        conf = {"high": "✅", "medium": "⚠️", "low": "❓"}.get(r.confidence, "")
        print(f"  {conf} {r.category.upper()}: {r.action}")
        print(f"     Reason: {r.reason}")

    print(f"\nBEST DATES: {result.best_travel_dates}")
    print(f"AVOID: {result.avoid_dates}")
    print(f"ESTIMATED SAVINGS: {result.estimated_savings}")

    print(f"\nSUMMARY")
    print(f"  {result.summary}")

    print(f"\nSOURCES ({len(result.sources)} references)")
    for url in result.sources[:10]:
        print(f"  • {url}")

    return result


if __name__ == "__main__":
    main()
