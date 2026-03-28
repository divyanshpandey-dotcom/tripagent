# Skill Architecture Reference

## Overview

TripAgent uses a skill-based architecture where each capability is a self-contained module. An LLM-powered orchestrator routes user queries to the right skill(s).

## Flow

```
User Message → Skill Orchestrator (Claude) → Skill Plan → Execute → Results
```

## Adding a New Skill

1. Create `skills/your_skill/skill.py`
2. Define `SkillManifest` — name, description, triggers, required/optional inputs
3. Extend `BaseSkill`, implement `execute(params) -> SkillResult`
4. Use `self.web_search(query)` for search, `self.emit()` for progress events
5. Register in `skills/registry.py`

## Skill Interface

```python
class MySkill(BaseSkill):
    manifest = SkillManifest(
        name="my_skill",
        description="What it does",
        triggers=["keyword1", "keyword2"],
        inputs_required=["param1"],
        inputs_optional=["param2"],
    )

    def execute(self, params: dict) -> SkillResult:
        results = self.web_search("query")
        # analyze with Claude...
        return SkillResult(skill_name="my_skill", success=True, data={...}, summary="...", sources=[...])
```

## Shared Tools (from BaseSkill)

- `self.web_search(query, max_results=3)` — Tavily search with event emission
- `self.format_search_context(query, results)` — Format results into LLM context
- `self.emit(EventType, message, data)` — Emit progress events for UI

## Current Skills

| Skill | Triggers | Required Inputs |
|-------|----------|-----------------|
| flight_search | find flights, fly from | origin, destination |
| hotel_search | find hotels, where to stay | destination |
| best_time_to_book | when to book, cheapest month | origin, destination, travel_month |
| itinerary_planner | plan itinerary, things to do | destination |
| destination_intel | visa, weather, festivals | destination |
| trip_compare | compare, vs, which is better | destination_a, destination_b |
