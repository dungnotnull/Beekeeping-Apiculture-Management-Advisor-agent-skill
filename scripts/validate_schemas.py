"""Validate every assets/schemas/*.schema.json is well-formed and self-consistent,
and validate representative sample instances against each schema.

Stdlib only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from beekeep_advisor.jsonschema_lite import validate


SAMPLES = {
    "advisor-response.schema.json": {
        "skill": "beekeeping-apiculture-advisor",
        "timestamp": "2026-08-10T12:00:00Z",
        "router": {"strategy": "chain_of_thought", "selected": ["varroa_disease"], "confidence": 1.0, "reasoning": "ok"},
        "advisors": [{"advisor": "varroa_disease", "methodology": "IPM", "references_cited": ["varroa-ipm-treatment-thresholds.md"], "result": {}}],
        "disclaimer": "General educational information; not professional advice.",
        "referral_required": True,
        "output": {"summary": "Treat now.", "next_steps": ["Re-monitor in 21 days."]},
        "token_usage": {"input_tokens": 100, "output_tokens": 50, "references_tokens": 80},
    },
    "inspection-report.schema.json": {
        "hive_id": "H1", "date": "2026-05-01",
        "weather": {"temp_c": 18, "forage": "moderate"},
        "population": {"frames_of_bees": 6, "trend": "improving"},
        "brood": {"pattern_score": "good", "frames_of_brood": 4, "eggs_present": True, "larvae_present": True, "capped_present": True},
        "queen": {"status": "inferred_from_eggs", "marked": False, "mark_color": None, "queen_cells": "none"},
        "stores": {"honey_frames": 2, "nectar_frames": 1, "pollen_frames": 1, "adequate_for_season": False},
        "health_screen": {"varroa_test": {"method": "sugar_shake", "mites_per_100_bees": 1.5, "mites_per_day": None, "date": "2026-05-01"}, "disease_flags": []},
        "trend": "improving",
        "actions": [{"action": "Feed 1:1 syrup; stores low.", "priority": "medium", "timing": "within 7 days"}],
    },
    "varroa-treatment-recommendation.schema.json": {
        "measurement": {"method": "sugar_shake", "mites_per_100_bees": 8.0, "mites_per_day": None, "date": "2026-08-10", "season": "late_summer_autumn"},
        "threshold_used": {"mites_per_100_bees": 3, "mites_per_day": 9, "source": "extension-standard reference"},
        "decision": "treat_now",
        "rationale": "Above threshold.",
        "ipm_plan": [{"tier": "soft_acaricide", "action": "Apply formic acid per label.", "timing": "within 7 days", "rotate_mode_of_action": True}],
        "remonitor_in_days": 21,
        "label_override_note": "Product labels and local extension guidance override these defaults.",
        "professional_referral": False,
    },
    "seasonal-action-plan.schema.json": {
        "hemisphere": "northern", "climate": "temperate",
        "bands": [{"period": "Apr-May", "priority_actions": ["Swarm prevention."], "key_risks": ["Swarming"], "swarm_risk": "high", "feeding_needed": False}],
        "next_immediate_actions": ["Inspect weekly for queen cells."],
        "disclaimer": "Temperate reference; local guidance overrides.",
    },
    "disease-screening-note.schema.json": {
        "observed_patterns": ["ropy cappings", "foul smell"],
        "candidate_conditions": [{"condition": "American Foulbrood (AFB)", "match_likelihood": "high", "basis": "Matched ropy cappings."}],
        "referral_required": True,
        "referral_target": "licensed apiary inspector / extension service",
        "immediate_biosecurity": ["Do not move equipment."],
        "disclaimer": "Awareness, not diagnosis.",
    },
}


def main() -> int:
    schema_dir = ROOT / "assets" / "schemas"
    failures = []
    for path in sorted(schema_dir.glob("*.schema.json")):
        name = path.name
        try:
            with path.open("r", encoding="utf-8-sig") as fh:
                schema = json.load(fh)
        except Exception as exc:
            failures.append(f"{name}: invalid JSON: {exc}")
            continue
        if "type" not in schema and "$ref" not in schema:
            failures.append(f"{name}: schema missing 'type'")
            continue
        sample = SAMPLES.get(name)
        if sample is None:
            print(f"[WARN] {name}: no sample provided (skipped instance check)")
            continue
        try:
            validate(sample, schema)
            print(f"[OK] {name}: sample valid")
        except Exception as exc:
            failures.append(f"{name}: sample validation failed: {exc}")

    if failures:
        print("\n[FAIL] schema validation errors:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("\n[OK] all schemas well-formed and samples valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
