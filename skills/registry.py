"""Skill registry — discovers, loads, and provides access to all skills."""

from skills.base import BaseSkill

_SKILL_MAP: dict[str, BaseSkill] = {}


def _register_all():
    """Import and register all skills."""
    if _SKILL_MAP:
        return

    from skills.flight_search.skill import FlightSearchSkill
    from skills.hotel_search.skill import HotelSearchSkill
    from skills.best_time_to_book.skill import BestTimeToBookSkill
    from skills.itinerary_planner.skill import ItineraryPlannerSkill
    from skills.destination_intel.skill import DestinationIntelSkill
    from skills.trip_compare.skill import TripCompareSkill

    for cls in [FlightSearchSkill, HotelSearchSkill, BestTimeToBookSkill,
                ItineraryPlannerSkill, DestinationIntelSkill, TripCompareSkill]:
        skill = cls()
        _SKILL_MAP[skill.manifest.name] = skill


def get_skill(name: str) -> BaseSkill:
    """Get a skill instance by name."""
    _register_all()
    skill_cls = type(_SKILL_MAP[name])
    return skill_cls()  # Return fresh instance each time


def get_all_skills() -> list[BaseSkill]:
    _register_all()
    return list(_SKILL_MAP.values())


def get_skill_descriptions() -> str:
    """Return formatted skill descriptions for the LLM orchestrator."""
    _register_all()
    lines = []
    for skill in _SKILL_MAP.values():
        m = skill.manifest
        lines.append(
            f"- **{m.name}**: {m.description}\n"
            f"  Triggers: {', '.join(m.triggers)}\n"
            f"  Required inputs: {', '.join(m.inputs_required)}\n"
            f"  Optional inputs: {', '.join(m.inputs_optional)}"
        )
    return "\n\n".join(lines)
