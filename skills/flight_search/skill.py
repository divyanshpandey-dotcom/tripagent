import json
import anthropic
from skills.base import BaseSkill, SkillManifest, SkillResult
from core_events import EventType

MANIFEST = SkillManifest(
    name="flight_search",
    description="Search for flights between cities with real-time price comparison across OTAs",
    triggers=["find flights", "flight from", "flight to", "cheapest flight", "fly from", "book flight", "flight prices", "airfare"],
    inputs_required=["origin", "destination"],
    inputs_optional=["date", "budget", "travel_class", "travelers"],
)

ANALYZE_PROMPT = """You are a flight search analyst. Given web search results about flights, extract structured data.
Return JSON only:
{
  "flights": [
    {"airline": "name", "price": "price", "departure": "time", "arrival": "time", "stops": "0/1/2", "duration": "Xh Ym", "source": "booking platform"}
  ],
  "cheapest": {"airline": "name", "price": "price", "details": "brief"},
  "booking_links": [
    {"platform": "name", "url": "url from results", "price": "price found", "label": "cheapest/best value"}
  ],
  "summary": "2-sentence summary of best options"
}
Only use data from the search results. Do not hallucinate prices."""


class FlightSearchSkill(BaseSkill):
    manifest = MANIFEST

    def execute(self, params: dict) -> SkillResult:
        origin = params["origin"]
        destination = params["destination"]
        date = params.get("date", "")
        budget = params.get("budget", "")

        self.emit(EventType.AGENT_START, f"Searching flights {origin} → {destination}")

        queries = [
            f"flights {origin} to {destination} {date} prices",
            f"cheap flights {origin} {destination} {date} comparison",
            f"skyscanner {origin} to {destination} {date}",
        ]

        all_context = []
        all_sources = []
        for q in queries:
            try:
                results = self.web_search(q)
                ctx, srcs = self.format_search_context(q, results)
                all_context.append(ctx)
                all_sources.extend(srcs)
            except Exception as e:
                self.emit(EventType.AGENT_DONE, f"Search failed for '{q}': {e}")

        self.emit(EventType.AGENT_DONE, f"Flight search complete. {len(set(all_sources))} sources found.")

        # Analyze with Claude
        try:
            client = anthropic.Anthropic()
            user_content = f"Route: {origin} to {destination} {date}\nBudget: {budget}\n\n{''.join(all_context)}"
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                system=ANALYZE_PROMPT,
                messages=[{"role": "user", "content": user_content}],
            )
        except Exception as e:
            return SkillResult(
                skill_name="flight_search",
                success=False,
                data={"error": str(e)},
                summary=f"Claude API error during flight search: {e}",
                sources=list(set(all_sources)),
            )

        text = response.content[0].text
        if "```" in text:
            text = text.split("```json")[-1].split("```")[0].strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            # Retry with a simpler prompt
            try:
                retry_response = client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=1500,
                    system="Extract flight info as JSON. Return ONLY valid JSON with keys: flights, cheapest, booking_links, summary.",
                    messages=[{"role": "user", "content": user_content}],
                )
                retry_text = retry_response.content[0].text
                if "```" in retry_text:
                    retry_text = retry_text.split("```json")[-1].split("```")[0].strip()
                data = json.loads(retry_text)
            except (json.JSONDecodeError, Exception):
                data = {"summary": text}

        return SkillResult(
            skill_name="flight_search",
            success=True,
            data=data,
            summary=data.get("summary", ""),
            sources=list(set(all_sources)),
            booking_links=data.get("booking_links", []),
        )
