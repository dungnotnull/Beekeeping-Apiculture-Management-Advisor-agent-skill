"""Disease screening tool — awareness-level brood-disease pattern matching.

Returns a structured ``DiseaseScreeningNote`` (NOT a diagnosis) matching
``assets/schemas/disease-screening-note.schema.json``, ranking candidate conditions by
observed patterns and always setting ``referral_required=true``.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from .base import Tool


# Each condition: (name, list of (pattern regex, weight), biosecurity items, do_not items)
_CONDITIONS = [
    {
        "name": "American Foulbrood (AFB)",
        "signals": [
            (re.compile(r"ropy|threading|toothpick", re.I), 3),
            (re.compile(r"sunken.*capping|perforated capping|greasy capping", re.I), 2),
            (re.compile(r"scale.*cell|hard.*scale|dark scale", re.I), 2),
            (re.compile(r"foul|fishy odor|bad smell", re.I), 1),
            (re.compile(r"scattered|pepperbox|spotty brood", re.I), 1),
        ],
        "biosecurity": [
            "Do NOT move bees, comb, or equipment from the affected colony.",
            "Sterilize hive tools, gloves, and smoker between colonies (flame/bleach).",
            "Do not reuse frames; do not feed honey from suspect colonies.",
            "Isolate the suspect hive; mark it clearly.",
        ],
        "do_not": [
            "Do not attempt to diagnose or treat without official confirmation.",
            "Do not split, combine, or sell bees/equipment from the suspect colony.",
        ],
    },
    {
        "name": "European Foulbrood (EFB)",
        "signals": [
            (re.compile(r"yellow.*larva|brown larva|coiled.*abnormal|ragged larva", re.I), 2),
            (re.compile(r"uncapped.*larva|larva.*dying|melted larva", re.I), 2),
            (re.compile(r"rubbery scale|easily removed scale", re.I), 2),
            (re.compile(r"sour smell|sour odor", re.I), 1),
        ],
        "biosecurity": [
            "Sterilize tools between colonies; reduce robbing pressure.",
            "Do not move comb/equipment from the affected colony pending confirmation.",
            "Improve nutrition and consider a brood break under guidance.",
        ],
        "do_not": [
            "Do not apply antibiotics without veterinary/extension confirmation and authorization.",
        ],
    },
    {
        "name": "Chalkbrood",
        "signals": [
            (re.compile(r"chalky.*mummy|white mummy|black.*mummy|mummies", re.I), 3),
            (re.compile(r"hard.*chalk|chalk.*white|sporulating", re.I), 2),
        ],
        "biosecurity": [
            "Remove mummies from bottom board; improve ventilation and reduce moisture.",
            "Requeen with resistant stock; ensure nutrition.",
        ],
        "do_not": [
            "Do not assume severe disease — chalkbrood is often stress-associated and self-limiting.",
        ],
    },
    {
        "name": "Sacbrood virus (SBV)",
        "signals": [
            (re.compile(r"sac.*brood|canoe.*larva|fluid.*filled|darkened head", re.I), 3),
        ],
        "biosecurity": [
            "Address underlying Varroa and nutrition stress.",
            "Remove affected comb if heavy; requeen if persistent.",
        ],
        "do_not": [],
    },
    {
        "name": "Nosema (N. apis / N. ceranae)",
        "signals": [
            (re.compile(r"dysentery|fecal spotting|splatter.*frames|crawling bees|spring dwindling", re.I), 2),
        ],
        "biosecurity": [
            "Confirm via lab microscopy/PCR — signs alone are not diagnostic.",
            "Improve nutrition and reduce stress; sterilize comb from severely affected colonies.",
        ],
        "do_not": [
            "Do not medicate without veterinary/extension confirmation.",
        ],
    },
]


def _likelihood(score: int) -> str:
    if score >= 4:
        return "high"
    if score >= 2:
        return "moderate"
    return "low"


class DiseaseScreeningTool(Tool):
    name = "disease_screening"
    description = (
        "Awareness-level brood-disease pattern screening. Returns candidate conditions "
        "ranked by observed patterns and ALWAYS requires professional referral. Not a diagnosis."
    )

    def schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "required": ["observed_patterns"],
            "properties": {
                "observed_patterns": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                },
            },
        }

    def execute(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        observed: List[str] = list((arguments or {}).get("observed_patterns") or [])
        text = " ".join(observed).lower()
        candidates: List[Dict[str, Any]] = []
        biosecurity: List[str] = []
        do_not: List[str] = []
        for cond in _CONDITIONS:
            score = 0
            matched: List[str] = []
            for pattern, weight in cond["signals"]:
                if pattern.search(text):
                    score += weight
                    matched.append(pattern.pattern)
            if score > 0:
                candidates.append({
                    "condition": cond["name"],
                    "match_likelihood": _likelihood(score),
                    "basis": f"Matched patterns: {', '.join(matched)} (score {score}).",
                })
                biosecurity.extend(cond["biosecurity"])
                do_not.extend(cond["do_not"])
        if not candidates:
            candidates.append({
                "condition": "No specific brood-disease pattern matched",
                "match_likelihood": "low",
                "basis": "Observed patterns did not clearly match AFB/EFB/chalkbrood/SBV/Nosema signatures; still seek professional confirmation for any abnormal brood.",
            })
            biosecurity = ["Sterilize tools between colonies; monitor; photograph changes over time."]
        candidates.sort(key=lambda c: {"high": 3, "moderate": 2, "low": 1}[c["match_likelihood"]], reverse=True)
        # Deduplicate while preserving order.
        biosecurity = list(dict.fromkeys(biosecurity))
        do_not = list(dict.fromkeys(do_not))

        return {
            "observed_patterns": observed,
            "candidate_conditions": candidates,
            "referral_required": True,
            "referral_target": "licensed apiary inspector / extension entomologist",
            "immediate_biosecurity": biosecurity or ["Sterilize tools between colonies; do not move equipment pending confirmation."],
            "do_not": do_not or ["Do not diagnose or treat without professional confirmation."],
            "disclaimer": (
                "This is pattern-recognition awareness, not a diagnosis. Confirm with a "
                "licensed apiary inspector / extension entomologist before any treatment, "
                "movement, or equipment disposal."
            ),
        }
