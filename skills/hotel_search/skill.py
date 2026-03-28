import json
import anthropic
from skills.base import BaseSkill, SkillManifest, SkillResult
from core_events import EventType

MANIFEST = SkillManifest(
    name="hotel_search",
    description="Search and compare hotels at a destination with pricing, ratings, and booking links",
    triggers=["find hotels", "hotel in", "where to stay", "accommodation", "book hotel", "hotel prices", "resort", "hostel"],
    inputs_required=["destination"],
    inputs_optional=["date", "budget", "stars", "preferences"],
)

ANALYZE_PROMPT = """You are a hotel search analyst. Given web search results about hotels, extract structured data.
Return JSON only:
{
  "hotels": [
    {"name": "hotel name", "price_per_night": "price", "rating": "X/5 or X/10", "location": "area", "highlights": "brief perks", "source": "platform"}
  ],
  "cheapest": {"name": "hotel", "price_per_night": "price", "details": "brief"},
  "best_value": {"name": "hotel", "price_per_night": "price", "details": "why it's best value"},
  "booking_links": [
    {"platform": "name", "url": "url from results", "price": "price", "label": "cheapest/best value"}
  ],
  "summary": "2-sentence summary of best options"
}
Only use data from search results."""


class HotelSearchSkill(BaseSkill):
    manifest = MANIFEST

    def execute(self, params: dict) -> SkillResult:
        destination = params["destination"]
        date = params.get("date", "")
        budget = params.get("budget", "")
        preferences = params.get("preferences", "")

        self.emit(EventType.AGENT_START, f"Searching hotels in {destination}")

        queries = [
            f"best hotels in {destination} {date} prices reviews",
            f"cheap hotels {destination} {date} booking comparison",
            f"top rated {preferences} hotels {destination} {date}" if preferences else f"popular hotels {destination} {date}",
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

        self.emit(EventType.AGENT_DONE, f"Hotel search complete. {len(set(all_sources))} sources found.")

        try:
            client = anthropic.Anthropic()
            user_content = f"Destination: {destination} {date}\nBudget: {budget}\nPreferences: {preferences}\n\n{''.join(all_context)}"
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                system=ANALYZE_PROMPT,
                messages=[{"role": "user", "content": user_content}],
            )
        except Exception as e:
            return SkillResult(
                skill_name="hotel_search",
                success=False,
                data={"error": str(e)},
                summary=f"Claude API error during hotel search: {e}",
                sources=list(set(all_sources)),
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
                    max_tokens=1500,
                    system="Extract hotel info as JSON. Return ONLY valid JSON with keys: hotels, cheapest, best_value, booking_links, summary.",
                    messages=[{"role": "user", "content": user_content}],
                )
                retry_text = retry_response.content[0].text
                if "```" in retry_text:
                    retry_text = retry_text.split("```json")[-1].split("```")[0].strip()
                data = json.loads(retry_text)
            except (json.JSONDecodeError, Exception):
                data = {"summary": text}

        return SkillResult(
            skill_name="hotel_search",
            success=True,
            data=data,
            summary=data.get("summary", ""),
            sources=list(set(all_sources)),
            booking_links=data.get("booking_links", []),
        )
