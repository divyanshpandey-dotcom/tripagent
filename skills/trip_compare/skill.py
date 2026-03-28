from skills.base import BaseSkill, SkillManifest, SkillResult
from core_events import EventType


MANIFEST = SkillManifest(
    name="trip_compare",
    description="Compare two destinations or date ranges side-by-side across price, weather, events, and overall value",
    triggers=["compare", "vs", "versus", "or", "which is better", "difference between"],
    inputs_required=["destination_a", "destination_b"],
    inputs_optional=["origin", "travel_month", "budget"],
    chains=["best_time_to_book", "destination_intel"],
)


class TripCompareSkill(BaseSkill):
    manifest = MANIFEST

    def execute(self, params: dict) -> SkillResult:
        from skills.registry import get_skill

        dest_a = params["destination_a"]
        dest_b = params["destination_b"]
        origin = params.get("origin", "Hyderabad")
        month = params.get("travel_month", "April")
        year = params.get("travel_year", 2026)

        self.emit(EventType.AGENT_START, f"Comparing {dest_a} vs {dest_b}")

        results = {}
        for dest in [dest_a, dest_b]:
            self.emit(EventType.SEARCH_START, f"Researching {dest}...")

            # Run destination intel
            intel_data = {}
            intel_sources = []
            try:
                intel_skill = get_skill("destination_intel")
                intel_skill.attach_stream(self.stream)
                intel_result = intel_skill.execute({
                    "destination": dest, "origin": origin, "travel_month": month,
                })
                intel_data = intel_result.data
                intel_sources = intel_result.sources
            except Exception as e:
                self.emit(EventType.AGENT_DONE, f"Destination intel failed for {dest}: {e}")
                intel_data = {"error": str(e)}

            # Run best time to book
            btb_data = {}
            btb_sources = []
            try:
                btb_skill = get_skill("best_time_to_book")
                btb_skill.attach_stream(self.stream)
                btb_result = btb_skill.execute({
                    "origin": origin, "destination": dest,
                    "travel_month": month, "travel_year": year,
                })
                btb_data = btb_result.data
                btb_sources = btb_result.sources
            except Exception as e:
                self.emit(EventType.AGENT_DONE, f"Best time to book failed for {dest}: {e}")
                btb_data = {"error": str(e)}

            results[dest] = {
                "intel": intel_data,
                "booking": btb_data,
                "sources": intel_sources + btb_sources,
            }

        self.emit(EventType.AGENT_DONE, f"Comparison complete: {dest_a} vs {dest_b}")

        comparison = {
            "destinations": [dest_a, dest_b],
            "results": results,
        }

        # Build summary
        a_data = results[dest_a]["booking"]
        b_data = results[dest_b]["booking"]
        summary = f"{dest_a}: {a_data.get('summary', 'N/A')} | {dest_b}: {b_data.get('summary', 'N/A')}"

        all_sources = results[dest_a]["sources"] + results[dest_b]["sources"]

        return SkillResult(
            skill_name="trip_compare",
            success=True,
            data=comparison,
            summary=summary,
            sources=list(set(all_sources)),
        )
