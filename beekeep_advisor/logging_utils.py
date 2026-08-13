"""Structured logging utilities (stdlib only).

Provides a JSON-or-text logger that the runtime and hooks write to. Configuration is
driven by ``SkillConfig.runtime.log_level`` / ``log_format`` / ``log_file`` and the
``BEEKEEP_LOG_LEVEL`` environment override.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Any, Optional

_INITIALIZED = False


class _JsonFormatter(logging.Formatter):
    """Emit one compact JSON object per log record."""

    def format(self, record: logging.LogRecord) -> str:  # noqa: D401
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        # Attach any structured extra fields the caller passed.
        for key, value in record.__dict__.items():
            if key in payload or key.startswith("_") or key in {
                "args", "levelname", "name", "msg", "filename", "funcName",
                "lineno", "module", "pathname", "process", "processName",
                "thread", "threadName", "exc_info", "exc_text", "stack_info",
                "msecs", "relativeCreated", "created", "taskName",
            }:
                continue
            try:
                json.dumps(value)  # only keep JSON-serializable extras
                payload[key] = value
            except (TypeError, ValueError):
                payload[key] = repr(value)
        return json.dumps(payload, ensure_ascii=False)


def init_logging(
    level: str = "INFO",
    fmt: str = "json",
    log_file: Optional[str] = None,
) -> None:
    """Initialize root + package logging exactly once."""
    global _INITIALIZED
    if _INITIALIZED:
        return
    root = logging.getLogger("beekeep_advisor")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.propagate = False

    if root.handlers:
        root.handlers.clear()

    handler: logging.Handler
    if log_file:
        handler = logging.FileHandler(log_file, encoding="utf-8")
    else:
        handler = logging.StreamHandler(sys.stderr)

    if fmt.lower() == "json":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
    root.addHandler(handler)
    _INITIALIZED = True


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the ``beekeep_advisor`` namespace."""
    if not name.startswith("beekeep_advisor"):
        name = f"beekeep_advisor.{name}"
    return logging.getLogger(name)


def log_event(logger: logging.Logger, event: str, **fields: Any) -> None:
    """Emit a structured INFO event with an ``event`` field and arbitrary extras."""
    logger.info(event, extra={"event": event, **fields})
