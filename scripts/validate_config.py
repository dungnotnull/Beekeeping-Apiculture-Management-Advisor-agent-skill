"""Validate config/skill.config.json (+ feature flags) against config/config.schema.json.

Exits non-zero on failure. Stdlib only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from beekeep_advisor.config import load_config
from beekeep_advisor.jsonschema_lite import validate


def main() -> int:
    config_path = ROOT / "config" / "skill.config.json"
    schema_path = ROOT / "config" / "config.schema.json"
    flags_path = ROOT / "config" / "feature-flags.json"

    with schema_path.open("r", encoding="utf-8-sig") as fh:
        schema = json.load(fh)
    with config_path.open("r", encoding="utf-8-sig") as fh:
        raw = json.load(fh)
    if flags_path.exists():
        with flags_path.open("r", encoding="utf-8-sig") as fh:
            flags = json.load(fh)
        raw.setdefault("feature_flags", {}).update(flags)

    try:
        validate(raw, schema)
    except Exception as exc:
        print(f"[FAIL] config schema validation: {exc}")
        return 1

    cfg = load_config()
    print(f"[OK] config valid — skill={cfg.skill.name} v{cfg.skill.version} mode={cfg.effective_mode()}")
    print(f"[OK] llm_available={bool(cfg.llm.api_key and cfg.llm.base_url)} routing OK")
    print(f"[OK] feature_flags={cfg.feature_flags}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
