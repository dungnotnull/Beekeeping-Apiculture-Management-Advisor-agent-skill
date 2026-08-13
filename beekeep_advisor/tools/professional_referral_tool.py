"""Professional referral tool — emits the standing disclaimer + referral instruction.

A reusable, always-available tool advisors invoke to produce a guardrail-compliant
referral block whenever disease/treatment/movement/poisoning triggers appear.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from .base import Tool

_TRIGGERS = [
    (re.compile(r"\bfoulbrood\b|\bAFB\b|\bEFB\b", re.I), "licensed apiary inspector / extension service"),
    (re.compile(r"\bchalkbrood\b", re.I), "extension entomologist / apiary inspector"),
    (re.compile(r"\bnosema\b", re.I), "extension entomologist / veterinarian (lab confirmation)"),
    (re.compile(r"\bantibiotic", re.I), "veterinarian (apiary competence)"),
    (re.compile(r"\bimport.*bees?|export.*bees?|queen import|move.*colony", re.I), "local apiary registrar / agricultural ministry"),
    (re.compile(r"\bpesticide kill|bee kill|insecticide|poison", re.I), "extension service + pesticide regulatory authority"),
    (re.compile(r"\bcolony collapse|\bCCD\b", re.I), "extension service (multi-factor sampling)"),
    (re.compile(r"\btreatment failure|resistant", re.I), "extension entomologist (resistance testing)"),
]

_DISCLAIMER = (
    "This skill provides general, educational, and analytical information grounded in "
    "apiculture science. It is not professional advice and does not replace a local "
    "agricultural extension service, licensed apiary inspector, extension entomologist, "
    "or veterinarian."
)


class ProfessionalReferralTool(Tool):
    name = "professional_referral"
    description = (
        "Produce the standing disclaimer and, when triggered, an explicit professional "
        "referral block with biosecurity guidance."
    )

    def schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "required": ["context_text"],
            "properties": {
                "context_text": {"type": "string", "minLength": 1},
            },
        }

    def execute(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        text = (arguments or {}).get("context_text", "")
        targets: List[str] = []
        for pattern, target in _TRIGGERS:
            if pattern.search(text) and target not in targets:
                targets.append(target)
        referral_required = bool(targets)
        primary = targets[0] if targets else ""
        block = []
        if referral_required:
            block.append(
                f"Professional referral required: contact your {primary} before treating, "
                f"moving, or destroying colonies or equipment. Until then: do not move bees "
                f"or equipment from the affected colony, sterilize tools between colonies, "
                f"and keep records."
            )
        return {
            "disclaimer": _DISCLAIMER,
            "referral_required": referral_required,
            "referral_target": primary,
            "referral_block": " ".join(block),
        }
