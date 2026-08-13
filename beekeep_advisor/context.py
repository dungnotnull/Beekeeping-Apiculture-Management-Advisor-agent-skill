"""Context-window & token-budget management.

Provides a lightweight token estimator (~4 chars/token, conservative) and a
``ContextManager`` that tracks accumulated token usage for a turn, caps the number of
reference chunks injected, and reports remaining budget so advisors can avoid overflow.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .config import SkillConfig

# Conservative approximation: ~4 characters per token for English+markdown.
_CHARS_PER_TOKEN = 4.0


def estimate_tokens(text: str) -> int:
    """Estimate token count for ``text``."""
    if not text:
        return 0
    return max(1, int(round(len(text) / _CHARS_PER_TOKEN)))


@dataclass
class TurnBudget:
    """Live accounting for a single advisory turn."""

    max_context_tokens: int
    max_output_tokens: int
    used_input_tokens: int = 0
    used_output_tokens: int = 0
    references_tokens: int = 0
    references_injected: int = 0

    @property
    def remaining_input_tokens(self) -> int:
        return max(0, self.max_context_tokens - self.used_input_tokens)

    def consume_input(self, text: str) -> int:
        tokens = estimate_tokens(text)
        self.used_input_tokens += tokens
        return tokens

    def consume_output(self, text: str) -> int:
        tokens = estimate_tokens(text)
        self.used_output_tokens += tokens
        return tokens

    def add_reference(self, text: str, max_refs: int) -> bool:
        """Try to add a reference chunk; return False if budget/cap exhausted."""
        if self.references_injected >= max_refs:
            return False
        tokens = estimate_tokens(text)
        projected = self.used_input_tokens + tokens
        if projected > self.max_context_tokens - 512:  # keep a safety margin
            return False
        self.used_input_tokens += tokens
        self.references_tokens += tokens
        self.references_injected += 1
        return True


@dataclass
class ContextManager:
    config: SkillConfig
    history: List[dict] = field(default_factory=list)

    def new_turn(self) -> TurnBudget:
        enforce = self.config.feature_flags.token_budget_enforcement
        return TurnBudget(
            max_context_tokens=self.config.runtime.max_context_tokens if enforce else 10**9,
            max_output_tokens=self.config.runtime.max_output_tokens if enforce else 10**9,
        )

    def record_turn(self, user_text: str, response_text: str) -> None:
        self.history.append(
            {
                "user": user_text,
                "response": response_text,
                "input_tokens": estimate_tokens(user_text),
                "output_tokens": estimate_tokens(response_text),
            }
        )
        # Keep a bounded rolling history to bound memory growth.
        if len(self.history) > 12:
            self.history = self.history[-12:]
