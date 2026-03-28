"""Skill Orchestrator — Routes user queries to appropriate skill(s) using Claude."""

import json
import anthropic
from dotenv import load_dotenv
from core_events import EventStream, EventType
from skills.registry import get_skill, get_skill_descriptions
from skills.base import SkillResult

load_dotenv()

ROUTER_PROMPT = """You are the TripAgent skill router. Given a user message and conversation context, decide which skill(s) to execute.

## Available Skills

{skills}

## Response Format

Return JSON only — no other text:

For a single skill:
{{"plan": [{{"skill": "skill_name", "params": {{"param1": "value1", "param2": "value2"}}}}], "message": "brief message to user about what you're doing"}}

For chained skills (complex queries):
{{"plan": [
  {{"skill": "flight_search", "params": {{"origin": "X", "destination": "Y", "date": "Z"}}}},
  {{"skill": "hotel_search", "params": {{"destination": "Y", "date": "Z", "budget": "remaining"}}}},
  {{"skill": "itinerary_planner", "params": {{"destination": "Y", "duration_days": 5}}}}
], "message": "I'll search flights, hotels, and build an itinerary for you!"}}

If you need more info from the user:
{{"plan": [], "message": "your question to gather missing info", "need_input": true}}

If it's just chat (greeting, thanks, etc):
{{"plan": [], "message": "your response"}}

## Rules
- Pick the MINIMUM skills needed. Don't over-chain.
- If the user says "plan a trip", chain: best_time_to_book → flight_search → hotel_search → itinerary_planner
- If the user says "compare X vs Y", use trip_compare skill
- If only asking about visa/weather/tips, use destination_intel only
- Extract all parameters you can from the user message and conversation context
- For origin, default to context or ask. For travel_year, default to 2026.
- Return ONLY JSON."""


def route(user_message: str, chat_history: list[dict] = None, context: dict = None) -> dict:
    """Route a user message to the appropriate skill(s).

    Returns:
        dict with keys: plan (list of skill+params), message (str), need_input (bool)
    """
    client = anthropic.Anthropic()

    skills_desc = get_skill_descriptions()
    system = ROUTER_PROMPT.format(skills=skills_desc)

    if context:
        system += f"\n\nConversation context (previously gathered info): {json.dumps(context)}"

    messages = []
    if chat_history:
        for entry in chat_history[-8:]:
            messages.append({"role": entry["role"], "content": entry["content"]})
    messages.append({"role": "user", "content": user_message})

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=800,
        system=system,
        messages=messages,
    )

    text = response.content[0].text.strip()
    if "```" in text:
        text = text.split("```json")[-1].split("```")[0].strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"plan": [], "message": text}


def execute_plan(plan: list[dict], stream: EventStream = None) -> list[SkillResult]:
    """Execute a skill plan (list of skill+params) and return results.

    Individual skill failures are caught and recorded but do not stop the
    remaining skills in the plan from executing.
    """
    if stream is None:
        stream = EventStream()

    results = []
    for step in plan:
        skill_name = step["skill"]
        params = step.get("params", {})

        stream.emit("orchestrator", EventType.ORCHESTRATOR_THINKING,
                     f"Running skill: {skill_name}")

        try:
            skill = get_skill(skill_name)
            skill.attach_stream(stream)
        except Exception as e:
            stream.emit("orchestrator", EventType.ORCHESTRATOR_THINKING,
                         f"Skill '{skill_name}' not found, skipping: {e}")
            results.append(SkillResult(
                skill_name=skill_name,
                success=False,
                data={"error": str(e)},
                summary=f"Skill '{skill_name}' could not be loaded: {e}",
            ))
            continue

        try:
            result = skill.execute(params)
            results.append(result)
        except Exception as e:
            stream.emit("orchestrator", EventType.ORCHESTRATOR_THINKING,
                         f"Skill '{skill_name}' failed: {e}")
            results.append(SkillResult(
                skill_name=skill_name,
                success=False,
                data={"error": str(e)},
                summary=f"Error in {skill_name}: {str(e)}",
            ))

    succeeded = sum(1 for r in results if r.success)
    failed = len(results) - succeeded
    status = f"Completed {len(results)} skill(s): {succeeded} succeeded, {failed} failed"
    stream.emit("orchestrator", EventType.ORCHESTRATOR_DONE, status)

    return results
