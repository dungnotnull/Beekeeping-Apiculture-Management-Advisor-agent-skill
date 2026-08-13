"""Varroa & brood-disease advisor — IPM thresholds + diagnostic-awareness screening."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..base_advisor import AdvisorContext, AdvisorResult, BaseAdvisor


_MONTH_TO_SEASON = {
    # Northern temperate approximation for late-summer critical window.
    "spring": [3, 4, 5], "summer": [6, 7], "late_summer_autumn": [8, 9, 10],
    "winter": [11, 12, 1, 2],
}


class VarroaDiseaseAdvisor(BaseAdvisor):
    name = "varroa_disease"
    methodology = "Integrated Pest Management (Varroa destructor) + apiary disease-recognition awareness"

    intent_signals = [
        (re.compile(r"varroa|mite|mtd|sugar shake|alcohol wash|drop board", re.I), 1.0),
        (re.compile(r"foulbrood|\bAFB\b|\bEFB\b|chalkbrood|sacbrood|nosema|disease|diagnos", re.I), 1.0),
        (re.compile(r"treat(ment)?|threshold|ipm|acaricide|formic|oxalic|thymol|amitraz", re.I), 0.9),
        (re.compile(r"ropy|sunken capping|perforated|mummy|crawling bee|deformed wing", re.I), 0.9),
    ]

    def run(self, query: str, ctx: AdvisorContext) -> AdvisorResult:
        refs = self._cite_references(query, ctx)
        ref_names = [r.filename for r in refs]

        varroa_rec = self._run_varroa(query, ctx)
        disease_note = self._run_disease_screen(query, ctx)

        referral_required = bool(
            (varroa_rec and varroa_rec.get("professional_referral"))
            or (disease_note and disease_note.get("referral_required"))
        )
        referral_target = "extension entomologist / apiary inspector"

        fallback = self._build_fallback(query, refs, varroa_rec, disease_note)
        system = (
            "You are an apiculture IPM and disease-awareness educator. Apply the IPM "
            "framework (monitor → threshold → treat only when warranted → rotate modes of "
            "action → re-monitor) and disease-recognition awareness (NOT diagnosis). Always "
            "state the threshold used and the decision, and require professional referral for "
            "disease/acute mite loads. Cite methodologies by name. Under 320 words."
        )
        user = f"Question: {query}\n\nReferences: {', '.join(ref_names) or 'varroa-ipm-treatment-thresholds.md, brood-disease-diagnostic-awareness.md'}"
        if varroa_rec:
            user += f"\n\nVarroa recommendation:\nDecision={varroa_rec['decision']}; rationale={varroa_rec.get('rationale','')}"
        if disease_note:
            user += f"\n\nDisease screening note:\nCandidates: {', '.join(c['condition'] for c in disease_note['candidate_conditions'])}"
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
            result={
                "varroa_recommendation": varroa_rec,
                "disease_screening_note": disease_note,
            },
            summary=summary,
            referral_required=referral_required or guardrail.referral_required,
            referral_target=referral_target,
            fallback_used=fallback_used,
            fallback_reason=reason,
            citations=citations,
        )

    @staticmethod
    def _detect_season(query: str) -> str:
        if re.search(r"\bautumn\b|\bfall\b|late summer|winter prep|post-flow", query, re.I):
            return "late_summer_autumn"
        if re.search(r"\bspring\b", query, re.I):
            return "spring"
        if re.search(r"\bsummer\b", query, re.I):
            return "summer"
        if re.search(r"\bwinter\b", query, re.I):
            return "winter"
        month = re.search(r"\bmonth[:\s]+(\d{1,2})\b", query, re.I)
        if month:
            m = int(month.group(1))
            for season, months in _MONTH_TO_SEASON.items():
                if m in months:
                    return season
        return "unknown"

    @staticmethod
    def _parse_varroa(query: str) -> Optional[Dict[str, Any]]:
        m100 = re.search(r"([\d.]+)\s*(?:mites?\s*)?(?:/|per)\s*100\b", query, re.I)
        mday = re.search(r"([\d.]+)\s*(?:mites?\s*)?(?:/|per)\s*day\b", query, re.I)
        method = None
        if re.search(r"sugar shake|powdered sugar", query, re.I):
            method = "sugar_shake"
        elif re.search(r"alcohol wash", query, re.I):
            method = "alcohol_wash"
        elif re.search(r"drop board|sticky board|natural drop", query, re.I):
            method = "drop_board"
        if m100 or mday or method:
            return {
                "method": method or "sugar_shake",
                "season": VarroaDiseaseAdvisor._detect_season(query),
                "mites_per_100_bees": float(m100.group(1)) if m100 else None,
                "mites_per_day": float(mday.group(1)) if mday else None,
                "date": datetime.now().date().isoformat(),
                "harvest_honey_pending": bool(re.search(r"harvest|honey super on|flow on", query, re.I)),
            }
        return None

    def _run_varroa(self, query: str, ctx: AdvisorContext):
        parsed = self._parse_varroa(query)
        if not parsed:
            return None
        try:
            return ctx.registry.invoke_tool("varroa_threshold", parsed)
        except Exception:
            return None

    @staticmethod
    def _parse_disease(query: str) -> List[str]:
        patterns = []
        for kw in ["ropy", "threading", "sunken capping", "perforated capping", "greasy capping",
                   "scale in cell", "foul smell", "fishy odor", "pepperbox brood", "scattered brood",
                   "yellow larva", "brown larva", "ragged larva", "melted larva", "rubbery scale",
                   "chalky mummy", "white mummy", "black mummy", "mummies", "sac brood", "canoe larva",
                   "dysentery", "fecal spotting", "crawling bees"]:
            if re.search(kw, query, re.I):
                patterns.append(kw)
        # Also include explicit text the user gave after "symptoms:".
        m = re.search(r"symptoms?:\s*(.+)", query, re.I)
        if m:
            for piece in re.split(r"[;,]", m.group(1)):
                piece = piece.strip()
                if piece and piece not in patterns:
                    patterns.append(piece)
        if not patterns and re.search(r"disease|sick|brood.*problem|dying larva", query, re.I):
            patterns.append("abnormal brood reported")
        return patterns

    def _run_disease_screen(self, query: str, ctx: AdvisorContext):
        observed = self._parse_disease(query)
        if not observed:
            return None
        try:
            return ctx.registry.invoke_tool("disease_screening", {"observed_patterns": observed})
        except Exception:
            return None

    @staticmethod
    def _build_fallback(query: str, refs, varroa_rec, disease_note) -> str:
        lines = ["Applying the **IPM framework** and **disease-recognition awareness**:"]
        if varroa_rec:
            m = varroa_rec["measurement"]
            lines.append("")
            lines.append(f"Varroa: {m['mites_per_100_bees']}/100 bees ({m['mites_per_day']}/day), "
                         f"season={m['season']}. Decision: **{varroa_rec['decision']}**.")
            lines.append(varroa_rec.get("rationale", ""))
            lines.append("IPM plan: " + " → ".join(
                f"[{step['tier']}] {step['action']}" for step in varroa_rec["ipm_plan"]
            ))
            lines.append(varroa_rec["label_override_note"])
            lines.append(f"Re-monitor in {varroa_rec['remonitor_in_days']} days.")
        else:
            lines.append("No mite measurement parsed from your message — obtain a quantified "
                         "test (sugar shake / alcohol wash / drop board) and report mites/100 bees "
                         "or mites/day with the date before a treat/no-treat decision.")
        if disease_note:
            lines.append("")
            lines.append("Disease screening (awareness, NOT diagnosis):")
            for c in disease_note["candidate_conditions"]:
                lines.append(f"- {c['condition']} — {c['match_likelihood']} likelihood: {c['basis']}")
            lines.append("Immediate biosecurity: " + " ".join(disease_note["immediate_biosecurity"]))
            if disease_note["do_not"]:
                lines.append("Do NOT: " + " ".join(disease_note["do_not"]))
            lines.append(f"Referral required: {disease_note['referral_target']}.")
        if refs:
            lines.append("")
            lines.append("Grounding: " + ", ".join(r.filename for r in refs) + ".")
        return "\n".join(lines)
