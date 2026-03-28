import json
import anthropic
from skills.base import BaseSkill, SkillManifest, SkillResult
from core_events import EventType

MANIFEST = SkillManifest(
    name="itinerary_planner",
    description="Build a day-by-day travel itinerary with activities, timings, and estimated costs",
    triggers=["plan itinerary", "what to do in", "day plan", "things to do", "travel plan", "itinerary for", "activities in", "sightseeing"],
    inputs_required=["destination"],
    inputs_optional=["duration_days", "interests", "budget", "date"],
)

ANALYZE_PROMPT = """You are a travel itinerary planner. Given web search results about a destination, create a structured day-by-day itinerary.
Return JSON only:
{
  "destination": "city/country",
  "duration_days": N,
  "itinerary": [
    {
      "day": 1,
      "title": "Day theme",
      "activities": [
        {"time": "9:00 AM", "activity": "name", "location": "area", "duration": "2 hours", "cost": "$X", "tip": "brief tip"}
      ]
    }
  ],
  "total_estimated_cost": "total for activities only",
  "travel_tips": ["tip 1", "tip 2"],
  "summary": "2-sentence overview of the itinerary"
}
Base on real places and costs from the search results. Group activities geographically to minimize travel."""


class ItineraryPlannerSkill(BaseSkill):
    manifest = MANIFEST

    def execute(self, params: dict) -> SkillResult:
        destination = params["destination"]
        days = params.get("duration_days", 5)
        interests = params.get("interests", "")
        budget = params.get("budget", "")

        self.emit(EventType.AGENT_START, f"Planning {days}-day itinerary for {destination}")

        queries = [
            f"top things to do in {destination} tourist attractions",
            f"best {interests} activities in {destination}" if interests else f"{destination} must visit places",
            f"{destination} local food restaurants recommendations",
            f"{destination} travel tips local transport costs",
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

        self.emit(EventType.AGENT_DONE, f"Research complete. Building {days}-day plan...")

        try:
            client = anthropic.Anthropic()
            user_content = f"Destination: {destination}\nDays: {days}\nInterests: {interests}\nBudget: {budget}\n\n{''.join(all_context)}"
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2500,
                system=ANALYZE_PROMPT,
                messages=[{"role": "user", "content": user_content}],
            )
        except Exception as e:
            return SkillResult(
                skill_name="itinerary_planner",
                success=False,
                data={"error": str(e)},
                summary=f"Claude API error during itinerary planning: {e}",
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
                    max_tokens=2500,
                    system="Create a travel itinerary as JSON. Return ONLY valid JSON with keys: destination, duration_days, itinerary, total_estimated_cost, travel_tips, summary.",
                    messages=[{"role": "user", "content": user_content}],
                )
                retry_text = retry_response.content[0].text
                if "```" in retry_text:
                    retry_text = retry_text.split("```json")[-1].split("```")[0].strip()
                data = json.loads(retry_text)
            except (json.JSONDecodeError, Exception):
                data = {"summary": text}

        return SkillResult(
            skill_name="itinerary_planner",
            success=True,
            data=data,
            summary=data.get("summary", ""),
            sources=list(set(all_sources)),
        )
