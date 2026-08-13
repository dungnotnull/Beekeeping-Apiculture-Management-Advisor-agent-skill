"""Inspection & health advisor — standardized hive-assessment methodology."""

from __future__ import annotations

import re
from typing import Any, Dict

from ..base_advisor import AdvisorContext, AdvisorResult, BaseAdvisor


class InspectionHealthAdvisor(BaseAdvisor):
    name = "inspection_health"
    methodology = "Standardized hive-inspection assessment methodology (brood pattern, queen, stores)"

    intent_signals = [
        (re.compile(r"inspect|inspection|checklist|health check|assess.*(hive|colony)", re.I), 1.0),
        (re.compile(r"brood pattern|queen.*(performance|right)|spotty|solid brood|queenless", re.I), 1.0),
        (re.compile(r"frames of (bees|brood|honey)|stores|queen cell|laying worker", re.I), 0.9),
        (re.compile(r"what to look for|how to inspect|hive assessment", re.I), 0.8),
    ]

    def run(self, query: str, ctx: AdvisorContext) -> AdvisorResult:
        refs = self._cite_references(query, ctx)
        ref_names = [r.filename for r in refs]

        # Try to build a structured inspection report if the query contains numbers.
        report = None
        parsed = self._parse_observations(query)
        if parsed:
            try:
                report = ctx.registry.invoke_tool("inspection_checklist", parsed)
            except Exception:
                report = None

        fallback = self._build_fallback(query, refs, report)
        system = (
            "You are an apiculture extension educator. Apply the standardized hive-inspection "
            "methodology: observe entrance, temperament/population, brood nest, queen, stores, "
            "hardware, and pest/disease screen — in that order. Score the brood pattern and "
            "queen performance explicitly. Produce a prioritized action list applying the lag "
            "principle. Cite the methodology by name. Under 300 words."
        )
        user = f"Question: {query}\n\nReferences: {', '.join(ref_names) or 'hive-inspection-checklist.md, queen-and-brood-pattern-assessment.md'}"
        if report:
            user += f"\n\nStructured report from inspection_checklist tool:\n{self._fmt_report(report)}"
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
            result={"inspection_report": report} if report else {"topic": "inspection_methodology", "references": ref_names},
            summary=summary,
            referral_required=guardrail.referral_required,
            referral_target=guardrail.referral_target,
            fallback_used=fallback_used,
            fallback_reason=reason,
            citations=citations,
        )

    @staticmethod
    def _parse_observations(query: str) -> Dict[str, Any]:
        """Best-effort extraction of numeric observations from free text."""
        def grab(pattern):
            m = re.search(pattern, query, re.I)
            return float(m.group(1)) if m else None
        parsed: Dict[str, Any] = {}
        fb = grab(r"([\d.]+)\s*frames? of bees")
        fbr = grab(r"([\d.]+)\s*frames? of brood")
        fh = grab(r"([\d.]+)\s*frames? of honey")
        temp = grab(r"([\d.]+)\s*c|([\d.]+)\s*\u00b0c")
        mites = grab(r"([\d.]+)\s*(?:mites?\s*)?(?:/|per)\s*100\b")
        if fb is not None:
            parsed["frames_of_bees"] = fb
        if fbr is not None:
            parsed["frames_of_brood"] = fbr
        if fh is not None:
            parsed["honey_frames"] = fh
        if temp is not None:
            parsed["temp_c"] = temp
        if mites is not None:
            parsed["mites_per_100_bees"] = mites
            parsed["varroa_method"] = "sugar_shake"
        if re.search(r"\begg", query, re.I):
            parsed["eggs_present"] = True
        if re.search(r"queen cell|charged cell|ripe cell", query, re.I):
            parsed["queen_cells"] = "charged" if re.search(r"charged|ripe", query, re.I) else "cups_only"
        if re.search(r"queenless|no queen", query, re.I):
            parsed["queen_status"] = "queenless"
        return parsed

    @staticmethod
    def _fmt_report(report: Dict[str, Any]) -> str:
        parts = []
        parts.append(f"Brood pattern: {report['brood']['pattern_score']}; frames brood: {report['brood']['frames_of_brood']}")
        parts.append(f"Queen status: {report['queen']['status']}; queen cells: {report['queen']['queen_cells']}")
        parts.append(f"Stores honey frames: {report['stores']['honey_frames']} (adequate: {report['stores']['adequate_for_season']})")
        vt = report['health_screen']['varroa_test']
        parts.append(f"Varroa: method={vt['method']}, mites/100={vt['mites_per_100_bees']}")
        parts.append("Actions: " + "; ".join(a['action'] for a in report['actions']))
        return "\n".join(parts)

    @staticmethod
    def _build_fallback(query: str, refs, report) -> str:
        lines = [
            "Using the **standardized hive-inspection methodology**, inspect in this order: "
            "(A) entrance & landing board, (B) temperament & population, (C) brood nest — "
            "the diagnostic core, (D) queen assessment, (E) food stores, (F) hive structure, "
            "(G) pest/disease screen.",
            "",
            "On the brood nest: score the capped worker brood pattern (excellent <5% skips, "
            "good 5–15%, fair 15–30%, poor >30% pepperbox); confirm eggs (one per cell, "
            "upright) to infer queen presence within ~3 days; check capping appearance (flat/"
            "tan = healthy; sunken/perforated/greasy = investigate disease).",
            "",
            "Queen assessment: seen vs. inferred from eggs; classify queen cells as swarm "
            "(bottom of frames) vs. supersedure/emergency (face/sides). Poor pattern across "
            "two visits with no disease/Varroa/nutritional cause → consider requeening.",
        ]
        if report:
            lines.append("")
            lines.append("Structured report (from inspection_checklist tool):")
            lines.append(InspectionHealthAdvisor._fmt_report(report))
        lines.append("")
        lines.append("Record results as a structured InspectionReport; compare to the prior "
                     "visit to derive a trend; list prioritized actions applying the lag principle.")
        if refs:
            lines.append("Grounding: " + ", ".join(r.filename for r in refs) + ".")
        return "\n".join(lines)
