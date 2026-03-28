import json
import calendar
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import anthropic
from skills.base import BaseSkill, SkillManifest, SkillResult
from core_events import EventStream, EventType

MANIFEST = SkillManifest(
    name="best_time_to_book",
    description="Predict the optimal time to book flights and hotels using price analysis, demand signals, and booking patterns",
    triggers=["best time to book", "when to book", "cheapest month", "price prediction", "when should I book", "booking forecast"],
    inputs_required=["origin", "destination", "travel_month"],
    inputs_optional=["travel_year", "budget"],
)

CONSOLIDATE_PROMPT = """You are a travel booking advisor. Given research from 3 parallel searches (prices, demand signals, booking patterns), produce a JSON prediction.

Return JSON only:
{
  "route": "ORIGIN -> DESTINATION",
  "travel_month": "Month Year",
  "price_snapshot": {
    "current_avg_flight": "price with currency",
    "cheapest_dates": ["date range 1"],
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
    {"event": "Festival Name", "date": "Apr 12", "impact": "price impact description", "severity": "high"}
  ],
  "booking_recommendations": [
    {"category": "flights", "action": "Book now / Wait", "reason": "why", "confidence": "high"},
    {"category": "hotels", "action": "Book now / Wait", "reason": "why", "confidence": "medium"}
  ],
  "booking_links": [
    {"platform": "Name", "url": "url from results", "price": "price", "label": "cheapest"}
  ],
  "best_travel_dates": "specific date range",
  "avoid_dates": "specific dates and why",
  "estimated_savings": "X% vs last minute",
  "summary": "2-3 sentence recommendation"
}

RULES:
- Only use data from the research. Do not hallucinate.
- Every price must be traceable to a source URL.
- Be specific with dates and prices.
- Extract actual booking URLs from search results for booking_links."""


class BestTimeToBookSkill(BaseSkill):
    manifest = MANIFEST

    def _search_with_fallback(self, queries: list[str]) -> tuple[str, list[str]]:
        """Run a list of searches, continuing on individual failures."""
        ctx_parts, sources = [], []
        for q in queries:
            try:
                results = self.web_search(q)
                ctx, srcs = self.format_search_context(q, results)
                ctx_parts.append(ctx)
                sources.extend(srcs)
            except Exception as e:
                self.emit(EventType.AGENT_DONE, f"Search failed for '{q}': {e}")
        return "\n".join(ctx_parts), list(set(sources))

    def _search_prices(self, origin: str, dest: str, month: str, year: int) -> tuple[str, list[str]]:
        """Search for current flight/hotel prices."""
        queries = [
            f"flights {origin} to {dest} {month} {year} prices",
            f"cheap flights {origin} {dest} {month} {year} price comparison",
            f"{origin} to {dest} flight price calendar {month} {year}",
            f"hotels in {dest} {month} {year} prices per night",
        ]
        return self._search_with_fallback(queries)

    def _search_demand(self, dest: str, month: str, year: int) -> tuple[str, list[str]]:
        """Search for festivals, holidays, peak seasons."""
        queries = [
            f"{dest} {month} {year} events festivals holidays",
            f"{dest} peak season months tourist crowds",
            f"India school holidays {month} {year}",
            f"{dest} weather {month} best time to visit",
        ]
        return self._search_with_fallback(queries)

    def _search_booking_window(self, origin: str, dest: str) -> tuple[str, list[str]]:
        """Search for advance booking patterns."""
        queries = [
            f"best time to book flights to {dest} from {origin}",
            f"how far in advance to book {dest} hotels cheapest",
            f"airline sale patterns {origin} to Southeast Asia 2026",
            f"flight price trend weeks before departure {dest}",
        ]
        return self._search_with_fallback(queries)

    def _generate_fallback_links(self, origin: str, dest: str, month: str, year: int) -> list[dict]:
        """Generate search URLs for major booking platforms."""
        o, d = quote(origin), quote(dest)
        months = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
        m_num = months.get(month.lower(), 1)
        return [
            {"platform": "Google Flights", "url": f"https://www.google.com/travel/flights?q=flights+from+{o}+to+{d}+{month}+{year}", "price": "Compare", "label": "compare"},
            {"platform": "Skyscanner", "url": f"https://www.skyscanner.co.in/transport/flights/{o}/{d}/?oym={year}{m_num:02d}", "price": "Compare", "label": "compare"},
            {"platform": "MakeMyTrip", "url": f"https://www.makemytrip.com/flight/search?fromCity={o}&toCity={d}", "price": "Compare", "label": "compare"},
            {"platform": "ixigo", "url": f"https://www.ixigo.com/search/result/flight?from={o}&to={d}", "price": "Compare", "label": "compare"},
        ]

    def execute(self, params: dict) -> SkillResult:
        origin = params["origin"]
        dest = params["destination"]
        month = params["travel_month"]
        year = params.get("travel_year", 2026)

        self.emit(EventType.AGENT_START, f"Analyzing best time to book {origin} → {dest}, {month} {year}")

        # Run 3 research streams in parallel
        with ThreadPoolExecutor(max_workers=3) as executor:
            price_future = executor.submit(self._search_prices, origin, dest, month, year)
            demand_future = executor.submit(self._search_demand, dest, month, year)
            booking_future = executor.submit(self._search_booking_window, origin, dest)

        # Collect results, tolerating individual stream failures
        price_ctx, price_src = "", []
        demand_ctx, demand_src = "", []
        booking_ctx, booking_src = "", []
        try:
            price_ctx, price_src = price_future.result()
        except Exception as e:
            self.emit(EventType.AGENT_DONE, f"Price search stream failed: {e}")
        try:
            demand_ctx, demand_src = demand_future.result()
        except Exception as e:
            self.emit(EventType.AGENT_DONE, f"Demand search stream failed: {e}")
        try:
            booking_ctx, booking_src = booking_future.result()
        except Exception as e:
            self.emit(EventType.AGENT_DONE, f"Booking pattern search stream failed: {e}")

        all_sources = list(set(price_src + demand_src + booking_src))

        # Consolidate with Claude
        research = f"## PRICE RESEARCH\n{price_ctx}\n\n## DEMAND SIGNALS\n{demand_ctx}\n\n## BOOKING PATTERNS\n{booking_ctx}\n\n## SOURCE URLS\n{json.dumps(all_sources, indent=2)}"

        self.emit(EventType.AGENT_DONE, f"Research complete. Synthesizing {len(all_sources)} sources...")

        try:
            client = anthropic.Anthropic()
            user_content = f"Route: {origin} to {dest}\nTravel: {month} {year}\n\n{research}"
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                system=CONSOLIDATE_PROMPT,
                messages=[{"role": "user", "content": user_content}],
            )
        except Exception as e:
            return SkillResult(
                skill_name="best_time_to_book",
                success=False,
                data={"error": str(e)},
                summary=f"Claude API error during booking analysis: {e}",
                sources=all_sources,
                booking_links=self._generate_fallback_links(origin, dest, month, year),
            )

        text = response.content[0].text
        if "```" in text:
            text = text.split("```json")[-1].split("```")[0].strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            try:
                retry_response = client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=2000,
                    system="Analyze booking timing as JSON. Return ONLY valid JSON with keys: route, travel_month, price_snapshot, demand_signals, booking_recommendations, booking_links, best_travel_dates, summary.",
                    messages=[{"role": "user", "content": user_content}],
                )
                retry_text = retry_response.content[0].text
                if "```" in retry_text:
                    retry_text = retry_text.split("```json")[-1].split("```")[0].strip()
                data = json.loads(retry_text)
            except (json.JSONDecodeError, Exception):
                data = {"summary": text}

        # Add fallback booking links
        links = data.get("booking_links", [])
        if len(links) < 3:
            links.extend(self._generate_fallback_links(origin, dest, month, year))
            seen = set()
            unique = []
            for l in links:
                if l["platform"] not in seen:
                    seen.add(l["platform"])
                    unique.append(l)
            data["booking_links"] = unique

        return SkillResult(
            skill_name="best_time_to_book",
            success=True,
            data=data,
            summary=data.get("summary", ""),
            sources=all_sources,
            booking_links=data.get("booking_links", []),
        )
