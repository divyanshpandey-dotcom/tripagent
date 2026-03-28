import json
import anthropic
from skills.base import BaseSkill, SkillManifest, SkillResult
from core_events import EventType

MANIFEST = SkillManifest(
    name="destination_intel",
    description="Get travel intelligence: visa requirements, weather, festivals, local tips, safety info",
    triggers=["visa for", "visa to", "weather in", "festivals in", "travel tips", "is it safe", "currency in", "best time to visit", "travel requirements"],
    inputs_required=["destination"],
    inputs_optional=["origin", "travel_month"],
)

ANALYZE_PROMPT = """You are a travel intelligence analyst. Given web search results, compile comprehensive destination info.
Return JSON only:
{
  "destination": "name",
  "visa": {"required": true/false, "type": "e-visa/on arrival/etc", "cost": "amount", "processing_time": "X days", "details": "brief"},
  "weather": {"month": "month", "temperature": "range", "rainfall": "description", "best_for": "what activities"},
  "festivals_events": [{"name": "event", "date": "when", "impact": "how it affects travel"}],
  "safety": {"level": "safe/moderate/caution", "tips": ["tip1", "tip2"]},
  "currency": {"name": "currency name", "code": "XXX", "exchange_tip": "best way to exchange"},
  "local_tips": ["tip1", "tip2", "tip3"],
  "summary": "2-sentence overview"
}
Only use data from search results."""


class DestinationIntelSkill(BaseSkill):
    manifest = MANIFEST

    def execute(self, params: dict) -> SkillResult:
        destination = params["destination"]
        origin = params.get("origin", "India")
        month = params.get("travel_month", "")

        self.emit(EventType.AGENT_START, f"Gathering intel for {destination}")

        queries = [
            f"{destination} visa requirements for {origin} passport 2026",
            f"{destination} weather {month} temperature rainfall" if month else f"{destination} best time to visit weather",
            f"{destination} festivals events {month} 2026" if month else f"{destination} major festivals events",
            f"{destination} travel tips safety currency local advice",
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

        self.emit(EventType.AGENT_DONE, f"Intel gathered. {len(set(all_sources))} sources.")

        try:
            client = anthropic.Anthropic()
            user_content = f"Destination: {destination}\nTraveler from: {origin}\nMonth: {month}\n\n{''.join(all_context)}"
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                system=ANALYZE_PROMPT,
                messages=[{"role": "user", "content": user_content}],
            )
        except Exception as e:
            return SkillResult(
                skill_name="destination_intel",
                success=False,
                data={"error": str(e)},
                summary=f"Claude API error during destination intel: {e}",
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
                    system="Extract destination info as JSON. Return ONLY valid JSON with keys: destination, visa, weather, festivals_events, safety, currency, local_tips, summary.",
                    messages=[{"role": "user", "content": user_content}],
                )
                retry_text = retry_response.content[0].text
                if "```" in retry_text:
                    retry_text = retry_text.split("```json")[-1].split("```")[0].strip()
                data = json.loads(retry_text)
            except (json.JSONDecodeError, Exception):
                data = {"summary": text}

        return SkillResult(
            skill_name="destination_intel",
            success=True,
            data=data,
            summary=data.get("summary", ""),
            sources=list(set(all_sources)),
        )
