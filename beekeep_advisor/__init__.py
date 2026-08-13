"""Beekeeping & Apiculture Management Advisor — production runtime package.

A modular, registry-based agent skill runtime implementing a chain-of-thought router,
specialized sub-advisors, lifecycle hooks, deterministic tools, RAG grounding over
/references, type-safe configuration, structured logging, and an LLM client with a
deterministic rules-based fallback so the skill never hard-fails.

Public entry point: ``beekeep_advisor.runner.Runner``.
"""

from .config import SkillConfig, load_config
from .errors import (
    AdvisorError,
    ConfigError,
    LLMError,
    RouterError,
    ToolError,
    ValidationError,
)
from .logging_utils import get_logger, init_logging
from .runner import Runner

__all__ = [
    "Runner",
    "SkillConfig",
    "load_config",
    "AdvisorError",
    "ConfigError",
    "LLMError",
    "RouterError",
    "ToolError",
    "ValidationError",
    "get_logger",
    "init_logging",
]

__version__ = "1.0.0"
