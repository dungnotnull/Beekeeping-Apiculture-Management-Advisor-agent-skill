"""Type-safe configuration management.

Loads ``config/skill.config.json``, merges ``config/feature-flags.json`` overrides,
applies environment-variable overrides (including secrets), validates the result
against ``config/config.schema.json``, and exposes an immutable ``SkillConfig``.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

from .errors import ConfigError
from .jsonschema_lite import validate

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_CONFIG_DIR = _PROJECT_ROOT / "config"


@dataclass(frozen=True)
class SkillMeta:
    name: str
    version: str
    language: str
    disclaimer_required: bool


@dataclass(frozen=True)
class RuntimeConfig:
    mode: str
    max_context_tokens: int
    max_output_tokens: int
    reference_chunk_tokens: int
    max_references_per_turn: int
    log_level: str
    log_format: str
    log_file: Optional[str]


@dataclass(frozen=True)
class LLMConfig:
    provider: str
    base_url: Optional[str]
    api_key_env: str
    model: str
    temperature: float
    top_p: float
    timeout_seconds: int
    max_retries: int
    retry_backoff_seconds: float
    fallback_to_rules: bool
    # Resolved at load time; never persisted to config files.
    api_key: Optional[str] = field(default=None, repr=False)


@dataclass(frozen=True)
class RouterConfig:
    strategy: str
    confidence_threshold: float
    max_advisors_per_turn: int
    allow_general_route: bool


@dataclass(frozen=True)
class HooksConfig:
    enabled: bool
    emit_events: bool
    event_sinks: tuple


@dataclass(frozen=True)
class FeatureFlags:
    use_rule_fallback: bool
    structured_outputs: bool
    professional_referral_guardrail: bool
    seasonal_context_injection: bool
    rag_grounding: bool
    token_budget_enforcement: bool


@dataclass(frozen=True)
class SkillConfig:
    skill: SkillMeta
    runtime: RuntimeConfig
    llm: LLMConfig
    router: RouterConfig
    hooks: HooksConfig
    feature_flags: FeatureFlags
    project_root: Path

    @property
    def is_llm_available(self) -> bool:
        """True if an API key and base URL are configured for live LLM calls."""
        return bool(self.llm.api_key and self.llm.base_url)

    def effective_mode(self) -> str:
        """Resolve the runtime mode considering LLM availability."""
        if self.runtime.mode == "auto":
            return "llm" if self.is_llm_available else "rules"
        return self.runtime.mode


def _load_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except FileNotFoundError as exc:
        raise ConfigError(f"Missing config file: {path}", fallback=str(exc)) from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"Invalid JSON in {path}: {exc.msg} (line {exc.lineno})",
            fallback=f"Configuration file {path.name} is malformed and could not be parsed.",
        ) from exc


def _apply_env_overrides(raw: Dict[str, Any]) -> None:
    """Apply environment-variable overrides on top of the parsed config dict."""
    if (mode := os.environ.get("BEEKEEP_RUNTIME_MODE")):
        raw["runtime"]["mode"] = mode
    if (level := os.environ.get("BEEKEEP_LOG_LEVEL")):
        raw["runtime"]["log_level"] = level.upper()
    if (base := os.environ.get("BEEKEEP_LLM_BASE_URL")):
        raw["llm"]["base_url"] = base
    if (model := os.environ.get("BEEKEEP_LLM_MODEL")):
        raw["llm"]["model"] = model


def _merge_feature_flags(raw: Dict[str, Any], flag_overrides: Dict[str, Any]) -> None:
    base = raw.setdefault("feature_flags", {})
    for key, value in flag_overrides.items():
        if key not in base:
            raise ConfigError(
                f"Unknown feature flag in feature-flags.json: {key!r}",
                fallback="Remove the unknown flag from config/feature-flags.json.",
            )
        base[key] = value


def load_config(
    config_path: Optional[Path] = None,
    schema_path: Optional[Path] = None,
    flags_path: Optional[Path] = None,
) -> SkillConfig:
    """Load, merge, validate, and return the resolved ``SkillConfig``."""
    config_path = config_path or (_CONFIG_DIR / "skill.config.json")
    schema_path = schema_path or (_CONFIG_DIR / "config.schema.json")
    flags_path = flags_path or (_CONFIG_DIR / "feature-flags.json")

    raw = _load_json(config_path)
    if not isinstance(raw, dict):
        raise ConfigError(f"{config_path} must contain a JSON object")

    if flags_path.exists():
        flags = _load_json(flags_path)
        if not isinstance(flags, dict):
            raise ConfigError(f"{flags_path} must contain a JSON object")
        _merge_feature_flags(raw, flags)

    _apply_env_overrides(raw)

    schema = _load_json(schema_path)
    try:
        validate(raw, schema)
    except Exception as exc:  # ValidationError or ConfigError surfaced as ConfigError
        if isinstance(exc, ConfigError):
            raise
        raise ConfigError(
            f"Config validation failed: {exc}",
            fallback="Fix the configuration values in config/skill.config.json.",
        ) from exc

    llm_raw = raw["llm"]
    api_key = os.environ.get(llm_raw["api_key_env"])
    if not api_key:
        # Also accept a generic fallback env var for convenience.
        api_key = os.environ.get("OPENAI_API_KEY")

    llm = LLMConfig(
        provider=llm_raw["provider"],
        base_url=llm_raw.get("base_url") or os.environ.get("BEEKEEP_LLM_BASE_URL"),
        api_key_env=llm_raw["api_key_env"],
        model=llm_raw["model"],
        temperature=llm_raw["temperature"],
        top_p=llm_raw["top_p"],
        timeout_seconds=llm_raw["timeout_seconds"],
        max_retries=llm_raw["max_retries"],
        retry_backoff_seconds=llm_raw["retry_backoff_seconds"],
        fallback_to_rules=llm_raw["fallback_to_rules"],
        api_key=api_key,
    )

    return SkillConfig(
        skill=SkillMeta(**raw["skill"]),
        runtime=RuntimeConfig(**raw["runtime"]),
        llm=llm,
        router=RouterConfig(**raw["router"]),
        hooks=HooksConfig(
            enabled=raw["hooks"]["enabled"],
            emit_events=raw["hooks"]["emit_events"],
            event_sinks=tuple(raw["hooks"]["event_sinks"]),
        ),
        feature_flags=FeatureFlags(**raw["feature_flags"]),
        project_root=_PROJECT_ROOT,
    )

