"""Chain-of-thought router.

Scores the user query against each registered advisor's ``can_handle`` signal, emits an
explicit reasoning trace, and selects up to ``router.max_advisors_per_turn`` advisors
whose score meets ``router.confidence_threshold``. Falls back to a general route
(all advisors lightly weighted) when no advisor clears the threshold and
``allow_general_route`` is enabled.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Tuple

from .config import SkillConfig
from .errors import RouterError
from .logging_utils import get_logger, log_event


@dataclass
class RoutingDecision:
    strategy: str
    selected: List[str]
    confidence: float
    reasoning: str
    scores: List[Tuple[str, float]] = field(default_factory=list)


class ChainOfThoughtRouter:
    """Selects sub-advisors for a user query using a transparent scoring step."""

    GENERAL_KEYWORDS = (
        "bee", "bees", "hive", "hives", "colony", "colonies", "beekeeping",
        "apiculture", "beekeeper", "queen", "brood", "honey", "apis", "apiculture",
    )

    def __init__(self, config: SkillConfig, registry: Any) -> None:
        self.config = config
        self.registry = registry
        self._logger = get_logger("router")

    def route(self, query: str) -> RoutingDecision:
        advisors = self.registry.advisors()
        if not advisors:
            raise RouterError(
                "No advisors registered",
                fallback="The advisor registry is empty; no skill is available to answer.",
            )
        scored = []
        reasoning_steps = [f"Query: {query!r}"]
        for advisor in advisors:
            score = float(advisor.can_handle(query))
            scored.append((advisor.name, score))
            reasoning_steps.append(
                f"- {advisor.name}: can_handle={score:.2f}"
            )
        scored.sort(key=lambda x: x[1], reverse=True)

        threshold = self.config.router.confidence_threshold
        max_n = self.config.router.max_advisors_per_turn
        selected = [name for name, score in scored if score >= threshold][:max_n]

        if not selected and self.config.router.allow_general_route:
            # General route: pick advisors with any nonzero signal, else all (top 1).
            selected = [name for name, score in scored if score > 0][:max_n]
            if not selected:
                selected = [scored[0][0]]
            reasoning_steps.append(
                f"No advisor met threshold {threshold}; using general route -> {selected}"
            )
            confidence = max(score for _, score in scored) if scored else 0.0
        else:
            confidence = max((score for _, score in scored if score >= threshold), default=0.0)

        if not selected:
            raise RouterError(
                "No advisor selected and general route disabled",
                fallback="No specialized advisor matched this query.",
            )

        reasoning = "\n".join(reasoning_steps)
        log_event(self._logger, "route_selected", selected=selected,
                  confidence=confidence, strategy=self.config.router.strategy)
        return RoutingDecision(
            strategy=self.config.router.strategy,
            selected=selected,
            confidence=round(confidence, 3),
            reasoning=reasoning,
            scores=scored,
        )
