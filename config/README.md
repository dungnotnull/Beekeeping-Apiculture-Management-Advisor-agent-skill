# /config — Type-safe configuration management

This directory holds all system-wide configuration for the Beekeeping & Apiculture
Management Advisor skill. Configuration is loaded once at startup, validated against
a JSON Schema, and exposed to the runtime as an immutable, typed object
(see `beekeep_advisor/config.py`).

## Files

| File | Purpose |
|---|---|
| `skill.config.json` | The authoritative runtime configuration: skill metadata, runtime limits, LLM parameters, router strategy, hooks settings, and feature flags. |
| `config.schema.json` | JSON Schema (draft-07) used to validate `skill.config.json` at load time. Loading fails fast with a structured error if the config is invalid. |
| `feature-flags.json` | Human-editable override layer for feature flags. Values here are merged on top of `skill.config.json -> feature_flags` (non-flag keys are rejected). |

## Environment variables

The runtime reads environment variables for secrets and overrides. **Secrets are never
written into JSON files.**

| Variable | Purpose | Default |
|---|---|---|
| `BEEKEEP_LLM_API_KEY` | API key for the OpenAI-compatible LLM endpoint. | unset → rules-only mode |
| `BEEKEEP_LLM_BASE_URL` | Override the LLM base URL. | `llm.base_url` from config |
| `BEEKEEP_LLM_MODEL` | Override the model id. | `llm.model` from config |
| `BEEKEEP_RUNTIME_MODE` | Force `auto` / `llm` / `rules` / `dry_run`. | `runtime.mode` |
| `BEEKEEP_LOG_LEVEL` | Override log level. | `runtime.log_level` |

## Load order & precedence

1. `skill.config.json` (base)
2. `feature-flags.json` (flag overrides only)
3. Environment variables (highest precedence, secrets + overrides)

## Validation

Run `python scripts/validate_config.py` to validate the config against the schema
without starting the runtime.
