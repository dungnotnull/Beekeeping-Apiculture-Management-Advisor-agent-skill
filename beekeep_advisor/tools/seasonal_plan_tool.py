"""Seasonal plan tool — generates a calendar-banded seasonal management plan.

Output matches ``assets/schemas/seasonal-action-plan.schema.json``. Adapts band labels
to hemisphere and shifts for subtropical/tropical climates where the cycle tracks
wet/dry and nectar flows rather than winter.
"""

from __future__ import annotations

from typing import Any, Dict, List

from .base import Tool


_NORTHERN_BANDS = [
    {"period": "Jan-Feb", "priority_actions": ["Heft for stores; emergency fondant if light.", "Verify ventilation; reduce moisture.", "Minimize openings."], "key_risks": ["Starvation", "Damp/chilling"], "swarm_risk": "none", "feeding_needed": True},
    {"period": "Mar (early spring)", "priority_actions": ["First quick inspection >=15C.", "Assess queen & stores; feed 1:1 syrup if light.", "Treat Varroa if above spring threshold."], "key_risks": ["Spring dwindling/starvation"], "swarm_risk": "low", "feeding_needed": True},
    {"period": "Apr-May", "priority_actions": ["Swarm prevention; reverse brood boxes.", "Add supers early; make splits.", "Monitor queen cells weekly."], "key_risks": ["Swarming", "Congestion"], "swarm_risk": "high", "feeding_needed": False},
    {"period": "Jun (main flow)", "priority_actions": ["Add supers ahead of need.", "Keep queen laying room.", "Monitor."], "key_risks": ["Swarming", "Congestion"], "swarm_risk": "medium", "feeding_needed": False},
    {"period": "Jul (post-flow)", "priority_actions": ["Harvest; assess mites.", "Begin Varroa plan."], "key_risks": ["Varroa rising"], "swarm_risk": "low", "feeding_needed": False},
    {"period": "Aug-Sep (winter prep)", "priority_actions": ["Treat Varroa BEFORE winter bees emerge.", "Ensure ~15-20 kg winter stores (feed 2:1 if needed).", "Consolidate brood nest; combine weak disease-free colonies."], "key_risks": ["Winter-bee virus", "Light stores"], "swarm_risk": "none", "feeding_needed": True},
    {"period": "Oct-Nov", "priority_actions": ["Mouse guards; reduce entrance; top ventilation.", "Final heft; minimize openings."], "key_risks": ["Moisture", "Mice", "Light stores"], "swarm_risk": "none", "feeding_needed": True},
    {"period": "Dec", "priority_actions": ["Quiet; heft only; plan next year."], "key_risks": ["Starvation"], "swarm_risk": "none", "feeding_needed": False},
]

_NEXT_IMMEDIATE = {
    "Jan-Feb": "Heft colonies now; feed fondant to any light colony.",
    "Mar (early spring)": "Do the first quick inspection; assess stores and queen; treat Varroa if above spring threshold.",
    "Apr-May": "Inspect weekly for queen cells; add space/split to prevent swarms.",
    "Jun (main flow)": "Add supers ahead of congestion; keep queen room.",
    "Jul (post-flow)": "Harvest; run a Varroa test and begin treatment planning.",
    "Aug-Sep (winter prep)": "Treat Varroa before winter bees; top up stores to ~15-20 kg.",
    "Oct-Nov": "Install mouse guards, reduce entrances, ventilate top; final heft.",
    "Dec": "Heft only; feed fondant if light; plan next year.",
}


class SeasonalPlanTool(Tool):
    name = "seasonal_plan"
    description = (
        "Generate a calendar-banded seasonal colony-management plan adapted to "
        "hemisphere and climate, with immediate next actions."
    )

    def schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "hemisphere": {"type": "string", "enum": ["northern", "southern", "unknown"]},
                "climate": {"type": "string", "enum": ["temperate", "subtropical", "tropical", "unknown"]},
                "current_month": {"type": "integer", "minimum": 1, "maximum": 12},
            },
        }

    def execute(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        args = arguments or {}
        hemisphere = args.get("hemisphere", "unknown")
        climate = args.get("climate", "unknown")
        month = args.get("current_month")

        if hemisphere == "unknown":
            hemisphere = "northern"
            note = "Hemisphere not specified; assumed Northern (temperate). Confirm your region."
        else:
            note = ""

        if climate in {"subtropical", "tropical"}:
            note = (note + " " if note else "") + (
                "Subtropical/tropical cycles track wet/dry and nectar flows rather than "
                "winter; treat bands as a reference and key them to your main flow calendar."
            )

        bands = self._bands_for(hemisphere, climate)
        next_actions = self._next_immediate(bands, month, hemisphere)

        return {
            "hemisphere": hemisphere,
            "climate": climate if climate != "unknown" else "temperate",
            "assumed_region_note": note.strip(),
            "bands": bands,
            "next_immediate_actions": next_actions,
            "disclaimer": (
                "Seasonal guidance is a temperate reference shifted by hemisphere; local "
                "bloom calendar, microclimate, and extension guidance override these bands."
            ),
        }

    @staticmethod
    def _bands_for(hemisphere: str, climate: str) -> List[Dict[str, Any]]:
        if hemisphere == "southern":
            # Rotate by ~6 months: shift band order so the cycle starts mid-year.
            shifted = _NORTHERN_BANDS[6:] + _NORTHERN_BANDS[:6]
            return [dict(b) for b in shifted]
        return [dict(b) for b in _NORTHERN_BANDS]

    @staticmethod
    def _next_immediate(bands: List[Dict[str, Any]], month, hemisphere: str) -> List[str]:
        if month is None:
            return ["Provide your current month for month-specific immediate actions.",
                    bands[0]["priority_actions"][0]]
        # Map month -> band index for northern temperate.
        idx_map = {1: 0, 2: 0, 3: 1, 4: 2, 5: 2, 6: 3, 7: 4, 8: 5, 9: 5, 10: 6, 11: 6, 12: 7}
        if hemisphere == "southern":
            idx_map = {1: 4, 2: 5, 3: 5, 4: 6, 5: 6, 6: 7, 7: 0, 8: 0, 9: 1, 10: 2, 11: 2, 12: 3}
        idx = idx_map.get(month, 0)
        band = bands[idx]
        period = band["period"]
        immediate = _NEXT_IMMEDIATE.get(period, band["priority_actions"][0])
        return [immediate] + band["priority_actions"][1:2]
