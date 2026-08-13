"""Varroa threshold tool Ă¢â‚¬â€ IPM treatment-threshold decision engine.

Compares a measured mite load against season-specific extension-standard thresholds and
returns a structured recommendation matching
``assets/schemas/varroa-treatment-recommendation.schema.json``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .base import Tool


# (season -> mites/100 bees, mites/day) extension-standard thresholds.
_THRESHOLDS = {
    "spring": (3, 9),
    "summer": (5, 15),
    "late_summer_autumn": (3, 9),
    "winter": (3, 9),
}
_ACUTE = (10, 30)  # urgent collapse range


class VarroaThresholdTool(Tool):
    name = "varroa_threshold"
    description = (
        "Compare a measured Varroa mite load to season-specific IPM treatment thresholds "
        "and return a treat/no-treat/urgent decision with a tiered IPM plan."
    )

    def schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "required": ["method", "season"],
            "properties": {
                "method": {"type": "string", "enum": ["sugar_shake", "alcohol_wash", "drop_board"]},
                "season": {"type": "string", "enum": ["spring", "summer", "late_summer_autumn", "winter", "unknown"]},
                "mites_per_100_bees": {"type": ["number", "null"], "minimum": 0},
                "mites_per_day": {"type": ["number", "null"], "minimum": 0},
                "date": {"type": "string"},
                "harvest_honey_pending": {"type": "boolean"},
            },
        }

    def execute(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        args = arguments or {}
        method = args.get("method", "sugar_shake")
        season = args.get("season", "unknown")
        mites_100 = args.get("mites_per_100_bees")
        mites_day = args.get("mites_per_day")

        thr_100, thr_day = self._thresholds_for(season)
        decision, rationale = self._decide(mites_100, mites_day, thr_100, thr_day, season)
        ipm_plan = self._ipm_plan(decision, season, args.get("harvest_honey_pending", False))

        return {
            "measurement": {
                "method": method,
                "mites_per_100_bees": mites_100,
                "mites_per_day": mites_day,
                "date": args.get("date"),
                "season": season,
            },
            "threshold_used": {
                "mites_per_100_bees": thr_100,
                "mites_per_day": thr_day,
                "source": "extension-standard reference (local thresholds override)",
            },
            "decision": decision,
            "rationale": rationale,
            "ipm_plan": ipm_plan,
            "remonitor_in_days": 21 if decision in {"treat_now", "urgent_treat"} else 14,
            "label_override_note": (
                "Product labels and local extension guidance override these defaults. "
                "Never apply an off-label treatment; verify legal product availability "
                "and resistance status in your jurisdiction before treating."
            ),
            "professional_referral": decision == "urgent_treat",
        }

    @staticmethod
    def _thresholds_for(season: str) -> tuple:
        if season in _THRESHOLDS:
            return _THRESHOLDS[season]
        # Unknown season: use the most conservative (late-summer) thresholds.
        return _THRESHOLDS["late_summer_autumn"]

    @staticmethod
    def _decide(
        mites_100: Optional[float],
        mites_day: Optional[float],
        thr_100: int,
        thr_day: int,
        season: str,
    ) -> tuple:
        if mites_100 is None and mites_day is None:
            return "retest", "No mite measurement provided Ă¢â‚¬â€ obtain a quantified test (sugar shake / alcohol wash / drop board) before deciding."
        acute_100, acute_day = _ACUTE
        if (mites_100 is not None and mites_100 >= acute_100) or (mites_day is not None and mites_day >= acute_day):
            return "urgent_treat", f"Load {mites_100}/100 bees (or {mites_day}/day) is in the acute-collapse range (>= {acute_100}/100 or {acute_day}/day). Treat immediately and seek professional referral."
        over_100 = mites_100 is not None and mites_100 >= thr_100
        over_day = mites_day is not None and mites_day >= thr_day
        if over_100 or over_day:
            window = " Ă¢â‚¬â€ this is the critical pre-winter-beer treatment window" if season == "late_summer_autumn" else ""
            return "treat_now", f"Load {mites_100}/100 bees ({mites_day}/day) meets/exceeds the {season} threshold ({thr_100}/100 or {thr_day}/day){window}. Treat per the IPM ladder; re-monitor in 2-3 weeks."
        return "no_treatment_monitor", (
            f"Load {mites_100}/100 bees ({mites_day}/day) is below the {season} threshold "
            f"({thr_100}/100 or {thr_day}/day). No treatment now; re-monitor on schedule "
            f"(esp. before the late-summer winter-bee window)."
        )

    @staticmethod
    def _ipm_plan(decision: str, season: str, harvest_pending: bool) -> List[Dict[str, Any]]:
        if decision == "no_treatment_monitor":
            return [{
                "tier": "monitoring",
                "action": "Continue scheduled monitoring (sugar shake / drop board); re-test before late-summer winter-bee window.",
                "timing": "every 3-4 weeks",
                "rotate_mode_of_action": False,
            }]
        plan: List[Dict[str, Any]] = []
        plan.append({
            "tier": "biotechnical",
            "action": "Apply brood break / drone-brood trapping / screened bottom board to reduce mite reproduction; support monitoring.",
            "timing": "before/at treatment",
            "rotate_mode_of_action": False,
        })
        if harvest_pending and season in {"summer"}:
            plan.append({
                "tier": "soft_acaricide",
                "action": "Defer honey-bound treatments until after harvest; then apply a label-permitted soft acaricide (formic/oxalic/thymol per label and temperature window).",
                "timing": "immediately post-harvest",
                "rotate_mode_of_action": True,
            })
        else:
            plan.append({
                "tier": "soft_acaricide",
                "action": "Apply a label-permitted soft acaricide appropriate to the season and brood status (formic acid reaches under-capped mites; oxalic acid best during broodless/brood-break periods).",
                "timing": "within 7 days",
                "rotate_mode_of_action": True,
            })
        if decision == "urgent_treat":
            plan.append({
                "tier": "synthetic",
                "action": "If soft-acaricide insufficient or resistance status permits, use a synthetic acaricide per label; verify local resistance status first; rotate mode of action vs. last treatment.",
                "timing": "coordinate with extension",
                "rotate_mode_of_action": True,
            })
        plan.append({
            "tier": "monitoring",
            "action": "Re-monitor 2-3 weeks post-treatment to confirm efficacy; record product and result.",
            "timing": "21 days post-treatment",
            "rotate_mode_of_action": False,
        })
        return plan
