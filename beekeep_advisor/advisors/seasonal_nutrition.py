"""Seasonal management & nutrition advisor — swarm prevention + forage/feeding."""

from __future__ import annotations

import re
from typing import Any, Dict

from ..base_advisor import AdvisorContext, AdvisorResult, BaseAdvisor


class SeasonalNutritionAdvisor(BaseAdvisor):
    name = "seasonal_nutrition"
    methodology = "Swarm-prevention seasonal management + nutrition/forage-dearth supplemental feeding"

    intent_signals = [
        (re.compile(r"swarm|swarming|queen cell|split|artificial swarm|demaree", re.I), 1.0),
        (re.compile(r"feed|feeding|syrup|fondant|pollen sub|dearth|forage|stores|winter prep", re.I), 1.0),
        (re.compile(r"season|month|calendar|spring|summer|autumn|winter|when to", re.I), 0.7),
        (re.compile(r"starv|light colony|emergency feed|rob bing", re.I), 0.8),
    ]

    def run(self, query: str, ctx: AdvisorContext) -> AdvisorResult:
        refs = self._cite_references(query, ctx)
        ref_names = [r.filename for r in refs]

        season_args = self._parse_season_args(query)
        plan = None
        try:
            plan = ctx.registry.invoke_tool("seasonal_plan", season_args)
        except Exception:
            plan = None

        feeding = self._feeding_guidance(query)
        fallback = self._build_fallback(query, refs, plan, feeding)
        system = (
            "You are an apiculture seasonal-management and nutrition educator. Apply swarm-"
            "prevention (give space early, equalize, split, open brood nest) and nutrition/"
            "feeding principles (1:1 stimulate, 2:1 winter stores, fondant emergency, never "
            "feed unknown honey). Use the lag principle. Cite the methodology. Under 320 words."
        )
        user = f"Question: {query}\n\nReferences: {', '.join(ref_names) or 'swarm-prevention-seasonal-plan.md, nutrition-forage-dearth-feeding.md'}"
        if plan:
            user += f"\n\nSeasonal plan bands: {len(plan['bands'])}; immediate actions: {plan['next_immediate_actions']}"
        summary, fallback_used, reason = self._refine_or_fallback(ctx, system, user, fallback)
        citations, _papers, sources_line = self._cite_papers(ctx, ref_names, self.name)
        summary, guardrail = self._finalize_summary(ctx, summary)
        if sources_line:
            summary = summary.rstrip() + "\n\n" + sources_line
        ctx.hooks.emit("on_advisor_exit", advisor=self.name, references=ref_names)

        return AdvisorResult(
            advisor=self.name,
            methodology=self.methodology,
            references_cited=ref_names,
            result={"seasonal_plan": plan, "feeding_guidance": feeding},
            summary=summary,
            referral_required=guardrail.referral_required,
            referral_target=guardrail.referral_target,
            fallback_used=fallback_used,
            fallback_reason=reason,
            citations=citations,
        )

    @staticmethod
    def _parse_season_args(query: str) -> Dict[str, Any]:
        hemisphere = "unknown"
        if re.search(r"southern hemisphere|australia|new zealand|south africa|argentina|chile", query, re.I):
            hemisphere = "southern"
        elif re.search(r"northern hemisphere|europe|usa|canada|uk|north", query, re.I):
            hemisphere = "northern"
        climate = "temperate"
        if re.search(r"tropical|subtropical|wet.*dry|monsoon|equator", query, re.I):
            climate = "tropical" if re.search(r"tropical|equator", query, re.I) else "subtropical"
        month = None
        m = re.search(r"\bmonth[:\s]+(\d{1,2})\b", query, re.I)
        if m:
            month = int(m.group(1))
        else:
            # Map month names.
            names = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
                     "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12}
            for name, num in names.items():
                if re.search(rf"\b{name}\b", query, re.I):
                    month = num
                    break
        return {"hemisphere": hemisphere, "climate": climate, "current_month": month}

    @staticmethod
    def _feeding_guidance(query: str) -> Dict[str, Any]:
        feed = None
        if re.search(r"new (package|nuc|split)|starting|install", query, re.I):
            feed = {"type": "1:1 syrup", "reason": "stimulates comb drawing and buildup for new colony", "stop": "once comb is drawn / before honey supers go on"}
        elif re.search(r"winter prep|autumn|fall|winter stores|2:1", query, re.I):
            feed = {"type": "2:1 syrup", "reason": "top up to ~15-20 kg winter stores", "stop": "when stores adequate / bees stop taking"}
        elif re.search(r"winter.*light|emergency|fondant|candy board|starv", query, re.I):
            feed = {"type": "fondant / candy board on top bars", "reason": "emergency winter feeding accessible to cluster", "stop": "until flow resumes"}
        elif re.search(r"dearth|june gap|no nectar|dry spell", query, re.I):
            feed = {"type": "pollen sub + cautious syrup if stores low", "reason": "sustain brood during dearth; reduce entrances to limit robbing", "stop": "when flow resumes"}
        elif re.search(r"spring.*light|buildup|stimulat", query, re.I):
            feed = {"type": "1:1 syrup + pollen sub", "reason": "bridge to flow; prevent spring starvation", "stop": "when natural flow starts"}
        rules = [
            "Use white sucrose only; never feed honey from unknown sources.",
            "Feed in the evening to reduce robbing; reduce entrances during dearth feeding.",
            "Remove unused/dried pollen patties (small hive beetle risk).",
            "Avoid open yard feeding (spreads disease, triggers robbing).",
        ]
        return {"recommended": feed, "best_practices": rules}

    @staticmethod
    def _build_fallback(query: str, refs, plan, feeding) -> str:
        lines = ["Applying **swarm-prevention seasonal management** and **nutrition/feeding** principles."]
        if plan:
            lines.append("")
            lines.append(f"Seasonal plan ({plan['hemisphere']}, {plan['climate']}):")
            if plan.get("assumed_region_note"):
                lines.append(f"Note: {plan['assumed_region_note']}")
            if plan.get("next_immediate_actions"):
                lines.append("Immediate next actions: " + " ".join(plan["next_immediate_actions"][:2]))
            lines.append("Key bands (period → swarm risk / feeding):")
            for b in plan["bands"]:
                lines.append(f"- {b['period']}: swarm={b['swarm_risk']}, feeding_needed={b['feeding_needed']}")
        if re.search(r"swarm|queen cell|split", query, re.I):
            lines.append("")
            lines.append("Swarm prevention (most reliable first): give space early (add supers/drawn comb, reverse boxes); equalize colonies; make a split (artificial swarm); open the brood nest; clip queen / Demaree. Never rely on cutting queen cells alone — pair it with giving space or splitting, and re-check in 7–9 days.")
        if feeding.get("recommended"):
            f = feeding["recommended"]
            lines.append("")
            lines.append(f"Feeding: {f['type']} — {f['reason']} (stop: {f['stop']}).")
        lines.append("Best practices: " + " ".join(feeding["best_practices"]))
        if refs:
            lines.append("")
            lines.append("Grounding: " + ", ".join(r.filename for r in refs) + ".")
        return "\n".join(lines)
