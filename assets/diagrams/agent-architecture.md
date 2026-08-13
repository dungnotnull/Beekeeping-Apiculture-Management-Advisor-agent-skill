# Agent Architecture — Beekeeping & Apiculture Advisor

```mermaid
flowchart TD
    U[User request] --> R[Runner]
    R --> H1[hook: on_skill_enter]
    H1 --> CTX[ContextManager<br/>token budget + history]
    CTX --> RT[ChainOfThoughtRouter]
    RT -->|route| SUB{Sub-advisors}
    SUB --> A1[ColonyBiologyAdvisor]
    SUB --> A2[InspectionHealthAdvisor]
    SUB --> A3[VarroaDiseaseAdvisor]
    SUB --> A4[SeasonalNutritionAdvisor]
    A1 & A2 & A3 & A4 --> RL[ReferencesLoader<br/>RAG grounding]
    A1 & A2 & A3 & A4 --> TOOLS[ToolRegistry]
    TOOLS --> T1[InspectionChecklistTool]
    TOOLS --> T2[VarroaThresholdTool]
    TOOLS --> T3[SeasonalPlanTool]
    TOOLS --> T4[DiseaseScreeningTool]
    TOOLS --> T5[ProfessionalReferralTool]
    A1 & A2 & A3 & A4 --> LLM[LLMClient<br/>OpenAI-compatible<br/>+ rules fallback]
    A1 & A2 & A3 & A4 --> GUARD[GuardrailEngine<br/>disclaimer + referral]
    GUARD & LLM & TOOLS --> AGG[Result aggregation]
    AGG --> SV[SchemaValidator]
    SV --> H2[hook: on_skill_exit]
    H2 --> OUT[Structured AdvisorResponse + disclaimer]
```

## Component responsibilities

- **Runner** — lifecycle owner: builds context, fires hooks, invokes router, aggregates
  advisor results, enforces guardrails, validates output, returns the envelope.
- **ChainOfThoughtRouter** — scores the user request against each advisor's intent
  keywords/methodology; emits a reasoning trace and selects up to
  `router.max_advisors_per_turn` advisors above `router.confidence_threshold`.
- **Sub-advisors** — each specializes in one methodology cluster and produces a typed
  result; they may call tools and the LLM client; all cite reference files.
- **ReferencesLoader** — loads `/references`, indexes by keyword, returns top-N chunks
  within the token budget.
- **ToolRegistry** — discoverable tools with JSON-Schema inputs; advisors invoke them by
  name; handlers execute deterministic logic (no LLM needed).
- **LLMClient** — OpenAI-compatible chat completions; on missing key / error / timeout,
  falls back to a deterministic rules-based generator so the skill never hard-fails.
- **GuardrailEngine** — injects the standing disclaimer and forces referral when
  disease/treatment/movement triggers appear.
- **Hooks** — `on_skill_enter`, `on_advisor_enter`, `on_advisor_exit`, `on_tool_call`,
  `on_error`, `on_skill_exit`; emit structured events to configured sinks.
- **SchemaValidator** — stdlib draft-07 subset validator for all output schemas.
- **ContextManager** — tracks token usage; caps references injected per turn.
```
