"""Lifecycle hooks framework.

Hooks let external code observe and react to the skill lifecycle without coupling to
the runner internals. The runner emits events; registered handlers run synchronously
in registration order. A handler raising an exception is logged and skipped so a
misbehaving hook never breaks advisory output.

Lifecycle events:
  on_skill_enter, on_advisor_enter, on_advisor_exit, on_tool_call,
  on_error, on_skill_exit
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from .logging_utils import get_logger, log_event

HookHandler = Callable[[Dict[str, Any]], None]

_LIFECYCLE_EVENTS = {
    "on_skill_enter",
    "on_advisor_enter",
    "on_advisor_exit",
    "on_tool_call",
    "on_error",
    "on_skill_exit",
}


@dataclass
class HookEvent:
    name: str
    payload: Dict[str, Any]
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def as_dict(self) -> Dict[str, Any]:
        return {"event": self.name, "ts": self.timestamp, "payload": self.payload}


class HookRegistry:
    """Registry of lifecycle hook handlers keyed by event name."""

    def __init__(self, emit_events: bool = True, sinks: tuple = ("log",)) -> None:
        self._handlers: Dict[str, List[HookHandler]] = {e: [] for e in _LIFECYCLE_EVENTS}
        self.emit_events = emit_events
        self.sinks = sinks
        self._logger = get_logger("hooks")
        self._event_log: List[Dict[str, Any]] = []

    def register(self, event: str, handler: HookHandler) -> None:
        if event not in _LIFECYCLE_EVENTS:
            raise ValueError(f"Unknown lifecycle event: {event!r}")
        self._handlers[event].append(handler)

    def emit(self, event: str, **payload: Any) -> None:
        if not self.emit_events and not self._handlers[event]:
            return
        evt = HookEvent(name=event, payload=payload)
        if "log" in self.sinks:
            log_event(self._logger, event, **payload)
        if "memory" in self.sinks:
            self._event_log.append(evt.as_dict())
        if "stdout" in self.sinks:
            print(evt.as_dict())  # noqa: T201
        for handler in self._handlers[event]:
            try:
                handler(evt.as_dict())
            except Exception as exc:  # never let a hook break the turn
                self._logger.warning(
                    "hook handler for %s raised: %s", event, exc,
                    extra={"event": "hook_handler_error", "hook_event": event, "error": str(exc)},
                )

    @property
    def event_log(self) -> List[Dict[str, Any]]:
        """Return a copy of the in-memory event log (for sinks=memory)."""
        return list(self._event_log)


def build_default_hooks(config: Any) -> HookRegistry:
    """Build the default hook registry from ``SkillConfig``."""
    registry = HookRegistry(
        emit_events=config.hooks.emit_events,
        sinks=config.hooks.event_sinks,
    )
    return registry


def standard_log_sink(event: Dict[str, Any]) -> None:
    """A reusable log-only sink handler (also registered by default via emit)."""
    get_logger("hooks.sink").info(
        "lifecycle %s", event.get("event"),
        extra={"event": event.get("event"), "sink": "log"},
    )
