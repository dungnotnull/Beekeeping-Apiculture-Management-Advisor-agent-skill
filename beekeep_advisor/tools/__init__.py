"""Deterministic tools the advisors invoke.

Each tool exposes a JSON-Schema input contract and a pure ``execute`` handler returning a
structured dict (matching the corresponding ``assets/schemas/*.schema.json`` output where
applicable). Tools contain no LLM calls and no I/O, so they are deterministic and unit
testable. They are registered in the ``SkillRegistry`` and resolved by name.
"""

from .base import Tool
from .inspection_checklist_tool import InspectionChecklistTool
from .varroa_threshold_tool import VarroaThresholdTool
from .seasonal_plan_tool import SeasonalPlanTool
from .disease_screening_tool import DiseaseScreeningTool
from .professional_referral_tool import ProfessionalReferralTool

__all__ = [
    "Tool",
    "InspectionChecklistTool",
    "VarroaThresholdTool",
    "SeasonalPlanTool",
    "DiseaseScreeningTool",
    "ProfessionalReferralTool",
]
