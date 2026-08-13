"""Typed error hierarchy with graceful-fallback semantics.

Every operational error carries a ``fallback_message`` the runtime can surface to the
user instead of crashing, so a single LLM/tool/reference failure degrades gracefully.
"""

from __future__ import annotations

from typing import Optional


class BeekeepError(Exception):
    """Base error for the skill runtime."""

    def __init__(self, message: str, *, fallback: Optional[str] = None) -> None:
        super().__init__(message)
        self.fallback = fallback or (
            "The beekeeping advisor could not complete this request. "
            "Please rephrase your question or consult a local extension service."
        )


class ConfigError(BeekeepError):
    """Raised when configuration is missing, malformed, or fails schema validation."""


class ValidationError(BeekeepError):
    """Raised when an output or input fails JSON-Schema validation."""


class RouterError(BeekeepError):
    """Raised when the router cannot select any advisor and general route is disabled."""


class AdvisorError(BeekeepError):
    """Raised when a sub-advisor fails to produce a result."""


class ToolError(BeekeepError):
    """Raised when a tool handler fails or receives invalid arguments."""


class LLMError(BeekeepError):
    """Raised when an LLM call fails after retries and fallback is not usable."""
