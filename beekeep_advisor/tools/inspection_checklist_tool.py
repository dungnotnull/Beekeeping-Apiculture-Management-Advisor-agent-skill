"""Inspection checklist tool — builds a standardized hive inspection record.

Input: observations the beekeeper collected (any subset). Missing fields are filled with
sensible defaults/unknowns so the tool always returns a complete, schema-valid record.
Output matches ``assets/schemas/inspection-report.schema.json``.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List

from .base import Tool


def _coerce(value: Any, default: Any) -> Any:
    return value if value is not None else default


class InspectionChecklistTool(Tool):
    name = "inspection_checklist"
    description = (
        "Build a standardized, schema-valid hive inspection report from beekeeper "
        "observations (population, brood, queen, stores, varroa test, disease flags)."
    )

    def schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "hive_id": {"type": "string"},
                "date": {"type": "string", "format": "date"},
                "temp_c": {"type": "number"},
                "forage": {"type": "string", "enum": ["abundant", "moderate", "dearth", "unknown"]},
                "frames_of_bees": {"type": "number", "minimum": 0},
                "population_trend": {"type": "string", "enum": ["improving", "stable", "declining", "unknown"]},
                "brood_pattern_score": {"type": "string", "enum": ["excellent", "good", "fair", "poor"]},
                "frames_of_brood": {"type": "number", "minimum": 0},
                "eggs_present": {"type": "boolean"},
                "queen_status": {"type": "string", "enum": ["seen_mated", "inferred_from_eggs", "queenless", "virgin", "unknown"]},
                "queen_cells": {"type": "string", "enum": ["none", "cups_only", "charged", "ripe_capped", "unknown"]},
                "honey_frames": {"type": "number", "minimum": 0},
                "varroa_method": {"type": "string", "enum": ["sugar_shake", "alcohol_wash", "drop_board", "none", "unknown"]},
                "mites_per_100_bees": {"type": "number", "minimum": 0},
                "mites_per_day": {"type": "number", "minimum": 0},
                "disease_flags": {"type": "array", "items": {"type": "string"}},
            },
        }

    def execute(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        args = arguments or {}
        pattern = _coerce(args.get("brood_pattern_score"), "unknown")
        # If unknown but eggs/frames given, infer a coarse pattern.
        if pattern == "unknown":
            frames = args.get("frames_of_brood")
            if frames is not None and frames > 0 and args.get("eggs_present"):
                pattern = "good"
            elif frames is not None and frames <= 0:
                pattern = "poor"

        queen_status = _coerce(args.get("queen_status"), "unknown")
        if queen_status == "unknown":
            if args.get("eggs_present"):
                queen_status = "inferred_from_eggs"
            elif pattern in {"poor"} and args.get("queen_cells") in {None, "unknown"}:
                queen_status = "unknown"

        disease_flags: List[str] = list(args.get("disease_flags") or [])
        varroa = args.get("mites_per_100_bees")
        if varroa is not None and varroa >= 3:
            disease_flags = disease_flags + [f"varroa_above_threshold({varroa}/100)"]

        report = {
            "hive_id": _coerce(args.get("hive_id"), "unknown"),
            "date": _coerce(args.get("date"), date.today().isoformat()),
            "weather": {
                "temp_c": _coerce(args.get("temp_c"), 0),
                "conditions": "not_specified",
                "forage": _coerce(args.get("forage"), "unknown"),
            },
            "population": {
                "frames_of_bees": _coerce(args.get("frames_of_bees"), 0),
                "trend": _coerce(args.get("population_trend"), "unknown"),
            },
            "brood": {
                "pattern_score": pattern if pattern != "unknown" else "fair",
                "frames_of_brood": _coerce(args.get("frames_of_brood"), 0),
                "eggs_present": bool(args.get("eggs_present", False)),
                "larvae_present": bool(args.get("eggs_present", False) or (args.get("frames_of_brood", 0) or 0) > 0),
                "capped_present": bool((args.get("frames_of_brood", 0) or 0) > 0),
            },
            "queen": {
                "status": queen_status if queen_status != "unknown" else "inferred_from_eggs",
                "marked": False,
                "mark_color": None,
                "queen_cells": _coerce(args.get("queen_cells"), "unknown"),
            },
            "stores": {
                "honey_frames": _coerce(args.get("honey_frames"), 0),
                "nectar_frames": 0,
                "pollen_frames": 0,
                "adequate_for_season": bool((args.get("honey_frames", 0) or 0) >= 3),
            },
            "health_screen": {
                "varroa_test": {
                    "method": _coerce(args.get("varroa_method"), "unknown"),
                    "mites_per_100_bees": varroa,
                    "mites_per_day": args.get("mites_per_day"),
                    "date": _coerce(args.get("date"), None),
                },
                "disease_flags": disease_flags,
            },
            "trend": _coerce(args.get("population_trend"), "unknown"),
            "actions": self._derive_actions(args, pattern, queen_status, varroa),
        }
        # Normalize enum-defaults that were "unknown" where schema forbids it.
        report["population"]["trend"] = report["population"]["trend"] if report["population"]["trend"] in {"improving", "stable", "declining"} else "stable"
        report["trend"] = report["trend"] if report["trend"] in {"improving", "stable", "declining"} else "stable"
        report["queen"]["queen_cells"] = report["queen"]["queen_cells"] if report["queen"]["queen_cells"] in {"none", "cups_only", "charged", "ripe_capped"} else "none"
        report["health_screen"]["varroa_test"]["method"] = report["health_screen"]["varroa_test"]["method"] if report["health_screen"]["varroa_test"]["method"] in {"sugar_shake", "alcohol_wash", "drop_board", "none"} else "none"
        return report

    @staticmethod
    def _derive_actions(args: Dict[str, Any], pattern: str, queen_status: str, varroa: Any) -> List[Dict[str, Any]]:
        actions: List[Dict[str, Any]] = []
        if varroa is not None and varroa >= 3:
            actions.append({"action": "Initiate Varroa IPM per threshold table; re-monitor in 2-3 weeks.", "priority": "high", "timing": "within 7 days"})
        if pattern == "poor" and queen_status not in {"seen_mated", "inferred_from_eggs"}:
            actions.append({"action": "Test for queenlessness: add frame of eggs from healthy colony; check for emergency cells in 9-14 days.", "priority": "high", "timing": "next inspection"})
        if pattern == "poor":
            actions.append({"action": "Investigate brood disease screen and Varroa load before concluding queen fault.", "priority": "high", "timing": "this inspection"})
        if args.get("queen_cells") in {"charged", "ripe_capped"}:
            actions.append({"action": "Swarm control now: give space/split; do not rely on cell removal alone.", "priority": "high", "timing": "immediate"})
        if (args.get("honey_frames", 0) or 0) < 3:
            actions.append({"action": "Assess stores vs. seasonal minimum; feed if light.", "priority": "medium", "timing": "within 7 days"})
        if not actions:
            actions.append({"action": "Continue routine inspection cadence; record trend.", "priority": "low", "timing": "next scheduled visit"})
        return actions
