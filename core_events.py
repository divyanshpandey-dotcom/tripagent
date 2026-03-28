import time
from dataclasses import dataclass, field
from enum import Enum
from threading import Lock


class AgentStatus(Enum):
    IDLE = "idle"
    SEARCHING = "searching"
    DONE = "done"
    ERROR = "error"


class EventType(Enum):
    AGENT_START = "agent_start"
    SEARCH_START = "search_start"
    SEARCH_RESULT = "search_result"
    AGENT_DONE = "agent_done"
    ORCHESTRATOR_THINKING = "orchestrator_thinking"
    ORCHESTRATOR_DONE = "orchestrator_done"


@dataclass
class AgentEvent:
    agent: str  # "price_scanner", "demand_signal", "booking_window", "orchestrator"
    event_type: EventType
    message: str
    data: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


class EventStream:
    """Thread-safe event stream for agent progress tracking."""

    def __init__(self):
        self._events: list[AgentEvent] = []
        self._lock = Lock()
        self._agent_status: dict[str, AgentStatus] = {}
        self._agent_stats: dict[str, dict] = {}

    def emit(self, agent: str, event_type: EventType, message: str, data: dict = None):
        event = AgentEvent(agent=agent, event_type=event_type, message=message, data=data or {})
        with self._lock:
            self._events.append(event)
            if event_type == EventType.AGENT_START:
                self._agent_status[agent] = AgentStatus.SEARCHING
                self._agent_stats[agent] = {"searches_done": 0, "searches_total": 0, "results_found": 0}
            elif event_type == EventType.SEARCH_START:
                self._agent_stats.setdefault(agent, {})
                self._agent_stats[agent]["searches_total"] = self._agent_stats[agent].get("searches_total", 0) + 1
            elif event_type == EventType.SEARCH_RESULT:
                self._agent_stats.setdefault(agent, {})
                self._agent_stats[agent]["searches_done"] = self._agent_stats[agent].get("searches_done", 0) + 1
                self._agent_stats[agent]["results_found"] = self._agent_stats[agent].get("results_found", 0) + data.get("count", 0)
            elif event_type == EventType.AGENT_DONE:
                self._agent_status[agent] = AgentStatus.DONE

    def get_events(self, since_index: int = 0) -> list[AgentEvent]:
        with self._lock:
            return self._events[since_index:]

    def get_all_events(self) -> list[AgentEvent]:
        with self._lock:
            return list(self._events)

    def get_status(self, agent: str) -> AgentStatus:
        with self._lock:
            return self._agent_status.get(agent, AgentStatus.IDLE)

    def get_stats(self, agent: str) -> dict:
        with self._lock:
            return dict(self._agent_stats.get(agent, {}))

    @property
    def event_count(self) -> int:
        with self._lock:
            return len(self._events)
