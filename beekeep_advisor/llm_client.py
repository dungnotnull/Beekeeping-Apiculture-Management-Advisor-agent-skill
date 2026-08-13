"""LLM client — OpenAI-compatible chat completions with deterministic fallback.

The client uses only the Python standard library (``urllib``) for HTTP so the runtime
has no hard external dependency. When no API key/base URL is configured, or when a call
fails after configured retries, the client falls back to caller-supplied deterministic
text so the skill never hard-fails (``feature_flags.use_rule_fallback``).

The fallback text is produced by the advisor from its structured tool outputs, so the
fallback path still delivers grounded, methodology-cited, guardrail-compliant content.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import List, Optional

from .config import LLMConfig
from .errors import LLMError
from .logging_utils import get_logger, log_event


@dataclass
class ChatMessage:
    role: str
    content: str

    def as_dict(self) -> dict:
        return {"role": self.role, "content": self.content}


class LLMClient:
    """OpenAI-compatible chat completions client with graceful fallback."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self._logger = get_logger("llm")

    @property
    def available(self) -> bool:
        return bool(self.config.api_key and self.config.base_url)

    def complete(
        self,
        messages: List[ChatMessage],
        *,
        fallback_text: str,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Return a completion. Falls back to ``fallback_text`` on any failure."""
        if not self.available:
            log_event(self._logger, "llm_unavailable_fallback", reason="no_api_key_or_base_url")
            return fallback_text
        try:
            return self._call_api(messages, max_tokens=max_tokens)
        except Exception as exc:
            log_event(self._logger, "llm_call_failed_fallback",
                      error=str(exc), fallback_to_rules=self.config.fallback_to_rules)
            if self.config.fallback_to_rules:
                return fallback_text
            raise LLMError(
                f"LLM call failed and fallback is disabled: {exc}",
                fallback=fallback_text,
            ) from exc

    def _call_api(self, messages: List[ChatMessage], max_tokens: Optional[int]) -> str:
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.config.model,
            "messages": [m.as_dict() for m in messages],
            "temperature": self.config.temperature,
            "top_p": self.config.top_p,
            "max_tokens": max_tokens or 1024,
        }
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }
        last_exc: Optional[Exception] = None
        for attempt in range(self.config.max_retries + 1):
            try:
                req = urllib.request.Request(url, data=body, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    content = data["choices"][0]["message"]["content"]
                    log_event(self._logger, "llm_call_ok", attempt=attempt)
                    return content
            except urllib.error.HTTPError as exc:
                last_exc = exc
                if exc.code in (400, 401, 403, 404):
                    break  # non-retriable client errors
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_exc = exc
            if attempt < self.config.max_retries:
                time.sleep(self.config.retry_backoff_seconds * (attempt + 1))
        raise LLMError(f"LLM API call failed after retries: {last_exc}") from last_exc
