"""Runner — the skill's lifecycle owner and public entry point.

Wires config → logging → registry (advisors + tools) → references → LLM client →
guardrails → hooks → router → context. ``run(query)`` returns a validated
``AdvisorResponse`` envelope (matching ``assets/schemas/advisor-response.schema.json``).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .advisors import (
    ColonyBiologyAdvisor,
    InspectionHealthAdvisor,
    SeasonalNutritionAdvisor,
    VarroaDiseaseAdvisor,
)
from .base_advisor import AdvisorContext, AdvisorResult
from .config import SkillConfig, load_config
from .context import ContextManager
from .errors import AdvisorError, BeekeepError, RouterError
from .guardrails import GuardrailEngine
from .hooks import HookRegistry, build_default_hooks
from .jsonschema_lite import validate
from .knowledge_brain import KnowledgeBrain
from .llm_client import LLMClient
from .logging_utils import get_logger, init_logging, log_event
from .references_loader import ReferencesLoader
from .registry import SkillRegistry
from .router import ChainOfThoughtRouter
from .tools import (
    DiseaseScreeningTool,
    InspectionChecklistTool,
    ProfessionalReferralTool,
    SeasonalPlanTool,
    VarroaThresholdTool,
)


class Runner:
    """Orchestrates a full advisory turn end-to-end."""

    def __init__(self, config: Optional[SkillConfig] = None) -> None:
        self.config = config or load_config()
        init_logging(
            level=self.config.runtime.log_level,
            fmt=self.config.runtime.log_format,
            log_file=self.config.runtime.log_file,
        )
        self.logger = get_logger("runner")
        self.hooks = build_default_hooks(self.config)
        self.registry = SkillRegistry()
        self.references = ReferencesLoader(self.config.project_root / "references")
        self.knowledge_brain = KnowledgeBrain(self.config.project_root / "assets" / "knowledge-brain.json")
        self.llm = LLMClient(self.config.llm)
        self.guardrails = GuardrailEngine(self.config)
        self.router = ChainOfThoughtRouter(self.config, self.registry)
        self.context = ContextManager(self.config)
        self._register_components()
        self._schemas = self._load_schemas()
        log_event(self.logger, "runner_initialized", mode=self.config.effective_mode(),
                  llm_available=self.llm.available)

    def _register_components(self) -> None:
        # Tools
        for tool in (
            InspectionChecklistTool(),
            VarroaThresholdTool(),
            SeasonalPlanTool(),
            DiseaseScreeningTool(),
            ProfessionalReferralTool(),
        ):
            self.registry.register_tool(tool)
        # Advisors
        for advisor in (
            ColonyBiologyAdvisor(self.config),
            InspectionHealthAdvisor(self.config),
            VarroaDiseaseAdvisor(self.config),
            SeasonalNutritionAdvisor(self.config),
        ):
            self.registry.register_advisor(advisor, capabilities=(advisor.methodology,))

    def _load_schemas(self) -> Dict[str, dict]:
        schema_dir = self.config.project_root / "assets" / "schemas"
        schemas: Dict[str, dict] = {}
        if schema_dir.exists():
            for path in schema_dir.glob("*.schema.json"):
                with path.open("r", encoding="utf-8-sig") as fh:
                    schemas[path.name] = json.load(fh)
        return schemas

    # ----- public API ----------------------------------------------------

    def run(self, query: str) -> Dict[str, Any]:
        """Run one advisory turn and return a validated response envelope."""
        if not query or not query.strip():
            raise BeekeepError("Empty query", fallback="Please ask a beekeeping question.")
        self.hooks.emit("on_skill_enter", query=query)
        budget = self.context.new_turn()
        budget.consume_input(query)

        # Route.
        try:
            decision = self.router.route(query)
        except RouterError as exc:
            self.hooks.emit("on_error", error=str(exc), stage="routing")
            return self._error_envelope(query, exc)

        # Run selected advisors.
        advisor_results: List[AdvisorResult] = []
        ctx = AdvisorContext(
            registry=self.registry,
            references=self.references,
            llm=self.llm,
            guardrails=self.guardrails,
            hooks=self.hooks,
            budget=budget,
            project_root=self.config.project_root,
            config=self.config,
            knowledge_brain=self.knowledge_brain,
        )

        for name in decision.selected:
            advisor = self.registry.get_advisor(name)
            self.hooks.emit("on_advisor_enter", advisor=name)
            try:
                result = advisor.run(query, ctx)
                advisor_results.append(result)
            except Exception as exc:
                self.hooks.emit("on_error", advisor=name, error=str(exc), stage="advisor")
                self.logger.exception("advisor %s failed", name,
                                      extra={"event": "advisor_error", "advisor": name})
                # Graceful degradation: skip the failed advisor, keep going.
                advisor_results.append(AdvisorResult(
                    advisor=name,
                    methodology=getattr(advisor, "methodology", ""),
                    references_cited=[],
                    result={},
                    summary=(
                        f"This sub-topic ({name}) could not be completed due to an internal "
                        f"error. Please consult the relevant reference or a local extension "
                        f"service."
                    ),
                    referral_required=False,
                    referral_target="",
                    fallback_used=True,
                    fallback_reason=f"advisor_error:{exc}",
                ))

        # Aggregate.
        envelope = self._build_envelope(query, decision, advisor_results, budget)
        self.hooks.emit("on_skill_exit", advisors=decision.selected,
                        referral_required=envelope["referral_required"])

        # Validate against the advisor-response schema when structured outputs are on.
        if self.config.feature_flags.structured_outputs:
            schema = self._schemas.get("advisor-response.schema.json")
            if schema:
                try:
                    validate(envelope, schema)
                except Exception as exc:
                    self.logger.warning("envelope schema validation failed: %s", exc,
                                        extra={"event": "envelope_validation_failed", "error": str(exc)})
        self.context.record_turn(query, envelope["output"]["summary"])
        return envelope

    # ----- helpers -------------------------------------------------------

    def _build_envelope(
        self,
        query: str,
        decision,
        results: List[AdvisorResult],
        budget,
    ) -> Dict[str, Any]:
        summaries = [r.summary for r in results if r.summary]
        combined_summary = "\n\n---\n\n".join(summaries) or "No advisor produced a summary."
        referral_required = any(r.referral_required for r in results)
        referral_target = next((r.referral_target for r in results if r.referral_target), "")
        fallback_used = any(r.fallback_used for r in results)
        fallback_reason = next((r.fallback_reason for r in results if r.fallback_reason), None)

        # Aggregate a deduped, order-stable citation list across advisors.
        all_citations: List[dict] = []
        for r in results:
            for cite in r.citations:
                if cite not in all_citations:
                    all_citations.append(cite)

        # Apply the standing disclaimer at the envelope level.
        guardrail = self.guardrails.evaluate(combined_summary)
        if self.config.feature_flags.professional_referral_guardrail:
            combined_summary = self.guardrails.apply(combined_summary, guardrail)
        if referral_required and not guardrail.referral_required:
            # Keep advisor-level referral flag authoritative.
            referral_required = True
        else:
            referral_required = referral_required or guardrail.referral_required

        next_steps: List[str] = []
        for r in results:
            if r.result.get("actions"):
                next_steps.extend(a["action"] for a in r.result["actions"] if isinstance(a, dict))
            if r.result.get("varroa_recommendation"):
                rec = r.result["varroa_recommendation"]
                next_steps.extend(step["action"] for step in rec.get("ipm_plan", []))
            if r.result.get("seasonal_plan"):
                next_steps.extend(r.result["seasonal_plan"].get("next_immediate_actions", []))
            if r.result.get("disease_screening_note"):
                note = r.result["disease_screening_note"]
                next_steps.extend(note.get("immediate_biosecurity", []))
        if not next_steps:
            next_steps.append("Record observations and re-inspect on the seasonal cadence; consult a local extension service for region-specific guidance.")

        return {
            "skill": self.config.skill.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "router": {
                "strategy": decision.strategy,
                "selected": decision.selected,
                "confidence": decision.confidence,
                "reasoning": decision.reasoning,
            },
            "advisors": [
                {
                    "advisor": r.advisor,
                    "methodology": r.methodology,
                    "references_cited": r.references_cited,
                    "result": r.result,
                    "citations": r.citations,
                }
                for r in results
            ],
            "disclaimer": guardrail.disclaimer,
            "referral_required": referral_required,
            "referral_target": referral_target or None,
            "fallback_used": fallback_used,
            "fallback_reason": fallback_reason,
            "citations": all_citations,
            "output": {
                "summary": combined_summary,
                "sections": [
                    {"advisor": r.advisor, "summary": r.summary, "result": r.result}
                    for r in results
                ],
                "next_steps": list(dict.fromkeys(next_steps))[:8],
                "structured": {
                    "advisors": [r.as_dict() for r in results],
                },
            },
            "token_usage": {
                "input_tokens": budget.used_input_tokens,
                "output_tokens": budget.used_output_tokens,
                "references_tokens": budget.references_tokens,
            },
        }

    def _error_envelope(self, query: str, error: BeekeepError) -> Dict[str, Any]:
        guardrail = self.guardrails.evaluate("")
        return {
            "skill": self.config.skill.name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "router": {"strategy": self.config.router.strategy, "selected": [], "confidence": 0.0, "reasoning": str(error)},
            "advisors": [],
            "disclaimer": guardrail.disclaimer,
            "referral_required": False,
            "referral_target": None,
            "fallback_used": True,
            "fallback_reason": str(error),
            "output": {
                "summary": error.fallback or "The advisor could not process this request.",
                "sections": [],
                "next_steps": ["Rephrase your question or consult a local extension service."],
                "structured": {},
            },
            "token_usage": {"input_tokens": 0, "output_tokens": 0, "references_tokens": 0},
        }

    def tool_definitions(self) -> List[Dict[str, Any]]:
        """Return OpenAI-style tool definitions for all registered tools."""
        return [t.as_definition() for t in self.registry.tools()]

    def list_advisors(self) -> List[str]:
        return [a.name for a in self.registry.advisors()]
