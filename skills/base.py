from __future__ import annotations
import json
import os
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from core_events import EventStream, EventType
from search.web_search import search


@dataclass
class SkillManifest:
    name: str
    description: str
    triggers: list[str]
    inputs_required: list[str]
    inputs_optional: list[str] = field(default_factory=list)
    chains: list[str] = field(default_factory=list)  # other skills this can chain


@dataclass
class SkillResult:
    skill_name: str
    success: bool
    data: dict
    summary: str
    sources: list[str] = field(default_factory=list)
    booking_links: list[dict] = field(default_factory=list)


class BaseSkill(ABC):
    """Base class for all TripAgent skills."""

    manifest: SkillManifest

    def __init__(self):
        self.stream: EventStream | None = None

    def attach_stream(self, stream: EventStream):
        self.stream = stream

    def emit(self, event_type: EventType, message: str, data: dict = None):
        if self.stream:
            self.stream.emit(self.manifest.name, event_type, message, data or {})

    def web_search(self, query: str, max_results: int = 3) -> list[dict]:
        """Shared tool: web search with event emission."""
        self.emit(EventType.SEARCH_START, query)
        results = search(query, max_results=max_results)
        titles = [r["title"][:50] for r in results if r["title"]]
        self.emit(EventType.SEARCH_RESULT, f"Found {len(results)} results", {
            "count": len(results), "query": query, "titles": titles,
        })
        return results

    def format_search_context(self, query: str, results: list[dict]) -> tuple[str, list[str]]:
        """Format search results into context string + source URLs."""
        parts = [f"\n--- Search: {query} ---"]
        sources = []
        for r in results:
            parts.append(f"[{r['title']}]({r['url']})\n{r['content']}")
            if r["url"]:
                sources.append(r["url"])
        return "\n".join(parts), sources

    @abstractmethod
    def execute(self, params: dict) -> SkillResult:
        """Execute the skill with given parameters."""
        pass
