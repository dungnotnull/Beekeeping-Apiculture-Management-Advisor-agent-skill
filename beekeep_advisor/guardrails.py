"""Guardrail engine — disclaimers and professional-referral enforcement.

Every substantive advisor output must (1) carry the standing disclaimer and (2) trigger
an explicit professional referral when disease/treatment/movement/poisoning triggers
appear. This module centralizes that logic so advisors cannot silently drop guardrails.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

from .config import SkillConfig

STANDING_DISCLAIMER = (
    "This skill provides general, educational, and analytical information grounded in "
    "apiculture science. It is not professional advice and does not replace a local "
    "agricultural extension service, licensed apiary inspector, extension entomologist, "
    "or veterinarian. Disease diagnosis and treatment, product use, hive placement, and "
    "colony registration are regulated locally — verify with your local authority before "
    "acting on any recommendation below."
)

# Trigger patterns (regex, case-insensitive) and their referral targets.
_REFERRAL_TRIGGERS = [
    (re.compile(r"\bamerican foulbrood\b|\bAFB\b", re.I), "licensed apiary inspector / extension service"),
    (re.compile(r"\beuropean foulbrood\b|\bEFB\b", re.I), "licensed apiary inspector / extension service"),
    (re.compile(r"\bfoulbrood\b", re.I), "licensed apiary inspector / extension service"),
    (re.compile(r"\bchalkbrood\b", re.I), "extension entomologist / apiary inspector"),
    (re.compile(r"\bnosema\b", re.I), "extension entomologist / veterinarian (lab confirmation)"),
    (re.compile(r"\bantibiotic", re.I), "veterinarian (apiary competence)"),
    (re.compile(r"\bimport(ing)?\b.*\bbees?\b|\bexport.*bees?\b|queen import", re.I), "local apiary registrar / agricultural ministry"),
    (re.compile(r"\bpesticide (kill|poison)|bee kill|insecticide exposure", re.I), "extension service + pesticide regulatory authority"),
    (re.compile(r"\bcolony collapse disorder\b|\bCCD\b", re.I), "extension service (multi-factor sampling)"),
    (re.compile(r"\btreatment failure\b|resistant mite", re.I), "extension entomologist (resistance testing)"),
]


@dataclass
class GuardrailResult:
    disclaimer: str
    referral_required: bool
    referral_target: str
    matched_triggers: List[str]


class GuardrailEngine:
    """Evaluates a query/result for disclaimer + referral requirements."""

    def __init__(self, config: SkillConfig) -> None:
        self.enabled = config.feature_flags.professional_referral_guardrail

    def evaluate(self, text: str) -> GuardrailResult:
        matched: List[str] = []
        target = ""
        if self.enabled:
            for pattern, referral_target in _REFERRAL_TRIGGERS:
                if pattern.search(text):
                    matched.append(pattern.pattern)
                    if not target:
                        target = referral_target
        return GuardrailResult(
            disclaimer=STANDING_DISCLAIMER,
            referral_required=bool(matched),
            referral_target=target or ("licensed apiary inspector / extension service" if matched else ""),
            matched_triggers=matched,
        )

    def apply(self, response_text: str, guardrail: GuardrailResult) -> str:
        """Append disclaimer (and referral if needed) to response prose."""
        parts = [response_text.rstrip()]
        if guardrail.referral_required:
            parts.append(
                f"\n\n**Professional referral required:** Based on the patterns described, "
                f"this requires confirmation by a qualified professional — contact your "
                f"{guardrail.referral_target}. Do not move bees or equipment from the "
                f"affected colony, observe biosecurity (sterilize tools between colonies), "
                f"and keep records until inspected."
            )
        parts.append(f"\n\n*Disclaimer:* {guardrail.disclaimer}")
        return "\n".join(parts)
