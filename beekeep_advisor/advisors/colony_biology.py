"""Colony-biology & seasonal-cycle advisor."""

from __future__ import annotations

import re
from typing import Any, Dict

from ..base_advisor import AdvisorContext, AdvisorResult, BaseAdvisor


class ColonyBiologyAdvisor(BaseAdvisor):
    name = "colony_biology"
    methodology = "Honeybee colony biology & superorganism seasonal-cycle theory"

    intent_signals = [
        (re.compile(r"biology|caste|worker|drone|queen.*(role|function)|superorganism", re.I), 1.0),
        (re.compile(r"seasonal cycle|annual cycle|winter bee|spring buildup|cluster", re.I), 1.0),
        (re.compile(r"how.*colony.*(work|grow|develop)|life cycle", re.I), 0.8),
        (re.compile(r"polyethism|brood.*ratio|phoretic|fat body", re.I), 0.9),
    ]

    def run(self, query: str, ctx: AdvisorContext) -> AdvisorResult:
        refs = self._cite_references(query, ctx)
        ref_names = [r.filename for r in refs]

        # Deterministic fallback prose grounded in the references.
        fallback = self._build_fallback(query, refs)
        system = (
            "You are an apiculture-science educator. Explain honeybee colony biology and "
            "the seasonal development cycle using the superorganism framework and the lag "
            "principle. Cite the methodology by name. Stay educational; flag professional "
            "referral only if disease/treatment arises. Keep under 250 words."
        )
        user = f"Question: {query}\n\nReference context (cite by filename):\n" + "\n".join(
            f"- {r.filename}: {r.title}" for r in refs
        )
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
            result={"topic": "colony_biology_seasonal_cycle", "references": ref_names},
            summary=summary,
            referral_required=guardrail.referral_required,
            referral_target=guardrail.referral_target,
            fallback_used=fallback_used,
            fallback_reason=reason,
            citations=citations,
        )

    @staticmethod
    def _build_fallback(query: str, refs) -> str:
        lines = [
            "Using the **superorganism seasonal-cycle framework**: a honey bee colony is "
            "managed at the colony level — population, brood, stores, and queen state — not "
            "the individual bee. Three castes (queen, workers, drones) divide labor, and "
            "workers follow age-based polyethism (nurse → forager).",
            "",
            "The annual cycle has four functional periods: early-spring buildup, spring–early-"
            "summer main flow/swarm season, late-summer–autumn winter-prep, and winter cluster. "
            "Two governing principles:",
            "1. **Lag principle** — a management action today affects colony state one worker "
            "generation later (~3–6 weeks); plan ahead of the flow, not during it.",
            "2. **Brood-to-adult ratio** — high brood + low adults = building but vulnerable; "
            "high adults + low brood = post-peak or a queen problem.",
            "",
            "Calendar alone is insufficient: colony-level indicators (population trend, brood "
            "pattern, stores) drive recommendations, and the applicable period depends on your "
            "hemisphere, climate, and current month.",
        ]
        if refs:
            lines.append("")
            lines.append("Grounding references: " + ", ".join(r.filename for r in refs) + ".")
        return "\n".join(lines)
