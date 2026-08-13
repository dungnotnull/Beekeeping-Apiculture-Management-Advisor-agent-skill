"""Base advisor — shared structure for specialized sub-advisors.

Each sub-advisor declares ``name``, ``methodology``, a keyword-weighted ``can_handle``
intent scorer, and a ``run`` method that (1) retrieves grounded references, (2) invokes
deterministic tools to build a structured result, (3) builds deterministic fallback prose
from that result, and (4) optionally refines the prose with the LLM client. All advisors
emit a ``methodology`` citation and the references they used.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .context import TurnBudget
from .guardrails import GuardrailEngine, GuardrailResult
from .hooks import HookRegistry
from .llm_client import ChatMessage, LLMClient
from .logging_utils import get_logger
from .references_loader import ReferenceDoc, ReferencesLoader
from .registry import SkillRegistry
from .knowledge_brain import KnowledgeBrain, Paper


@dataclass
class AdvisorContext:
    """Shared runtime context handed to each advisor invocation."""
    registry: SkillRegistry
    references: ReferencesLoader
    llm: LLMClient
    guardrails: GuardrailEngine
    hooks: HookRegistry
    budget: TurnBudget
    project_root: Any
    config: Any
    knowledge_brain: KnowledgeBrain


@dataclass
class AdvisorResult:
    advisor: str
    methodology: str
    references_cited: List[str]
    result: Dict[str, Any]
    summary: str
    referral_required: bool
    referral_target: str
    fallback_used: bool
    fallback_reason: Optional[str] = None
    citations: List[Dict[str, str]] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "advisor": self.advisor,
            "methodology": self.methodology,
            "references_cited": self.references_cited,
            "result": self.result,
            "summary": self.summary,
            "referral_required": self.referral_required,
            "referral_target": self.referral_target,
            "fallback_used": self.fallback_used,
            "fallback_reason": self.fallback_reason,
            "citations": self.citations,
        }


class BaseAdvisor:
    """Abstract base for specialized advisors."""

    name: str = "base"
    methodology: str = ""
    # (regex, weight) intent signals for can_handle scoring.
    intent_signals: List[Tuple[re.Pattern, float]] = []

    def __init__(self, config: Any) -> None:
        self.config = config
        self._logger = get_logger(f"advisor.{self.name}")

    def can_handle(self, query: str) -> float:
        text = query.lower()
        score = 0.0
        for pattern, weight in self.intent_signals:
            if pattern.search(text):
                score = max(score, weight)
        return min(1.0, score)

    def _cite_references(self, query: str, ctx: AdvisorContext) -> List[ReferenceDoc]:
        if not self.config.feature_flags.rag_grounding:
            return []
        return ctx.references.retrieve(
            query,
            budget=ctx.budget,
            max_refs=self.config.runtime.max_references_per_turn,
            chunk_tokens=self.config.runtime.reference_chunk_tokens,
        )

    def _refine_or_fallback(
        self,
        ctx: AdvisorContext,
        system_prompt: str,
        user_prompt: str,
        fallback_text: str,
    ) -> Tuple[str, bool, Optional[str]]:
        """Return (prose, fallback_used, fallback_reason)."""
        if not ctx.llm.available:
            return fallback_text, True, "no_llm_configured"
        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_prompt),
        ]
        try:
            text = ctx.llm.complete(
                messages, fallback_text=fallback_text,
                max_tokens=self.config.runtime.max_output_tokens,
            )
            # If the client returned the fallback verbatim, mark it as fallback.
            fallback_used = (text == fallback_text)
            return text, fallback_used, ("llm_unavailable_or_failed" if fallback_used else None)
        except Exception as exc:
            return fallback_text, True, f"llm_error:{exc}"

    def run(self, query: str, ctx: AdvisorContext) -> AdvisorResult:  # noqa: D401
        raise NotImplementedError

    MAX_CITATIONS = 8

    def _cite_papers(
        self, ctx: "AdvisorContext", ref_names: List[str], advisor_name: Optional[str] = None
    ) -> tuple:
        """Return (citations_list, papers, sources_line) for the references used.

        Prioritizes papers that ground both the advisor's methodology and a retrieved
        reference (most directly relevant), then other reference-grounding papers, capped
        to ``MAX_CITATIONS`` for readable, persuasive sourcing.
        """
        ref_papers = ctx.knowledge_brain.for_references(ref_names)
        advisor_papers = ctx.knowledge_brain.for_advisor(advisor_name) if advisor_name else []
        ordered: List[Paper] = []
        for p in advisor_papers:
            if p in ref_papers and p not in ordered:
                ordered.append(p)
        for p in ref_papers:
            if p not in ordered:
                ordered.append(p)
        papers = ordered[: self.MAX_CITATIONS]
        citations = [p.as_dict() for p in papers]
        sources_line = KnowledgeBrain.sources_line(papers)
        return citations, papers, sources_line

    # Helper to assemble a guardrail-aware summary.
    def _finalize_summary(self, ctx: AdvisorContext, summary: str) -> Tuple[str, GuardrailResult]:
        guardrail = ctx.guardrails.evaluate(summary)
        # The runner applies the disclaimer/referral at the envelope level too,
        # but advisors keep the referral note inside their summary when triggered.
        if guardrail.referral_required:
            summary = (
                summary.rstrip()
                + f"\n\n**Professional referral required:** Contact your "
                f"{guardrail.referral_target} before treating, moving, or destroying "
                f"colonies or equipment."
            )
        return summary, guardrail
