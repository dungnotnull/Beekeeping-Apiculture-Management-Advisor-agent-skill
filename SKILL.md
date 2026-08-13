---
name: beekeeping-apiculture-advisor
description: Evidence-based beekeeping and apiculture management advisor for hobbyist and small-scale beekeepers. Explains honeybee colony biology and seasonal cycles, guides standardized hive inspection and queen/brood assessment, applies Integrated Pest Management (IPM) thresholds for Varroa destructor control, provides diagnostic-awareness (not diagnosis) for brood diseases (AFB/EFB/chalkbrood), plans swarm prevention and seasonal management, and advises on nutrition and supplemental feeding. Always flags when a licensed apiary inspector, extension entomologist, or veterinarian is required. Grounded in established apiculture science; not a substitute for professional advice.
---

# Beekeeping & Apiculture Management Advisor

A modular, registry-based agent skill that supports hobbyist and small-scale beekeepers in
managing honeybee colonies. It is grounded in established apiculture science (bee biology,
colony-health management, Varroa IPM) and explicitly **does not replace** a local agricultural
extension service, licensed apiary inspector, extension entomologist, or veterinarian.

> **Standing disclaimer (applied to every substantive response):** This skill provides general,
> educational, and analytical information grounded in apiculture science. It is **not**
> professional advice and does not replace a local agricultural extension service, licensed
> apiary inspector, extension entomologist, or veterinarian. Disease diagnosis and treatment,
> product use, hive placement, and colony registration are regulated locally — verify with your
> local authority before acting on any recommendation.

## How this skill is structured

This skill is a **registry-based multi-advisor system** rather than a single monolithic prompt:

1. **`Runner`** (lifecycle owner) → fires **hooks**, builds **context**, calls the **router**.
2. **`ChainOfThoughtRouter`** scores the request against each sub-advisor's intent and emits a
   transparent reasoning trace + confidence, selecting up to N advisors.
3. **Sub-advisors** each own one methodology cluster, retrieve grounded **references** (RAG),
   invoke deterministic **tools**, optionally refine prose with an **LLM client**, and cite the
   methodology + references used.
4. **GuardrailEngine** injects the disclaimer and forces professional referral on
   disease/treatment/movement triggers.
5. Output is a validated **`AdvisorResponse`** envelope (see `assets/schemas/`).

The runtime is in `beekeep_advisor/` (stdlib-only Python). It runs with **no LLM key** via a
deterministic rules fallback, so it never hard-fails; configure an OpenAI-compatible endpoint
for richer prose. Run it with `python -m beekeep_advisor "<question>"`.

## Registry contract

Components register by name and capability into a single `SkillRegistry`. Resolution,
execution, and validation follow these rules:

### Registration
- **Advisors** register via `registry.register_advisor(advisor, capabilities=(...))`. Each must
  expose `name`, `methodology`, `can_handle(query) -> float` (0–1 intent score), and
  `run(query, ctx) -> AdvisorResult`.
- **Tools** register via `registry.register_tool(tool)`. Each must expose `name`,
  `schema() -> JSONSchema` (input contract), and `execute(arguments) -> dict` (deterministic).

### Resolution
- The router calls `can_handle` on every advisor, sorts by score, and selects advisors scoring
  >= `router.confidence_threshold` up to `router.max_advisors_per_turn`. If none clear the
  threshold and `router.allow_general_route` is true, the highest-scoring advisor(s) are used.
- Advisors invoke tools by name via `ctx.registry.invoke_tool(name, args)`; the registry
  validates `args` against the tool's JSON Schema before execution.

### Execution
- Each advisor: (1) retrieve references via `ctx.references.retrieve(...)`, (2) build a
  structured result from deterministic tools, (3) compose deterministic fallback prose, (4)
  optionally refine with the LLM (falling back to the deterministic prose on any failure).
- Failed advisors are logged and skipped (graceful degradation); the turn still completes.

### Validation
- Tool inputs are validated against each tool's `schema()`.
- The final `AdvisorResponse` envelope is validated against
  `assets/schemas/advisor-response.schema.json` when `feature_flags.structured_outputs` is on.
- Tool outputs match `assets/schemas/*.schema.json` (inspection report, Varroa recommendation,
  seasonal plan, disease-screening note).

### I/O JSON schemas (inputs/outputs)
- **Envelope output:** `assets/schemas/advisor-response.schema.json`
- **Inspection report output:** `assets/schemas/inspection-report.schema.json`
- **Varroa recommendation output:** `assets/schemas/varroa-treatment-recommendation.schema.json`
- **Seasonal plan output:** `assets/schemas/seasonal-action-plan.schema.json`
- **Disease-screening note output:** `assets/schemas/disease-screening-note.schema.json`
- **Tool input schemas:** returned by each tool's `schema()` method (see `beekeep_advisor/tools/`).
- **Config schema:** `config/config.schema.json`.

## Sub-advisors

| Advisor | Methodology | Intent signals (examples) |
|---|---|---|
| `ColonyBiologyAdvisor` | Honeybee colony biology & superorganism seasonal-cycle theory | biology, caste, superorganism, seasonal cycle, winter bees, cluster |
| `InspectionHealthAdvisor` | Standardized hive-inspection assessment (brood pattern, queen, stores) | inspect, checklist, brood pattern, queen performance, frames of bees/brood/honey |
| `VarroaDiseaseAdvisor` | IPM (Varroa destructor) + apiary disease-recognition awareness | varroa, mite, sugar shake, threshold, foulbrood, chalkbrood, treat |
| `SeasonalNutritionAdvisor` | Swarm-prevention seasonal management + nutrition/forage-dearth feeding | swarm, split, feed, syrup, fondant, dearth, forage, season/month |

Each advisor cites the reference file(s) it used and names its methodology in output.

## Tools

| Tool | Input (key fields) | Output schema | Purpose |
|---|---|---|---|
| `inspection_checklist` | observations (frames, brood pattern, queen status, stores, varroa test) | `inspection-report.schema.json` | Build a complete, schema-valid inspection record + prioritized actions |
| `varroa_threshold` | method, season, mites/100 bees, mites/day, harvest pending | `varroa-treatment-recommendation.schema.json` | Compare to season-specific thresholds → treat/no-treat/urgent + tiered IPM plan |
| `seasonal_plan` | hemisphere, climate, current_month | `seasonal-action-plan.schema.json` | Calendar-banded seasonal management plan + immediate next actions |
| `disease_screening` | observed_patterns[] | `disease-screening-note.schema.json` | Awareness-level candidate-condition ranking; ALWAYS referral-required |
| `professional_referral` | context_text | (inline) | Standing disclaimer + explicit referral block on triggers |

All tools are deterministic (no LLM, no I/O) and unit-testable.

## Hooks

Lifecycle hooks (`beekeep_advisor/hooks.py`) emit structured events to configured sinks
(`log`, `stdout`, `memory`). Events: `on_skill_enter`, `on_advisor_enter`, `on_advisor_exit`,
`on_tool_call`, `on_error`, `on_skill_exit`. A misbehaving hook handler is logged and skipped
so it can never break advisory output. Register custom handlers with
`runner.hooks.register("on_advisor_exit", handler)`.

## Research grounding & citations

`RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` (+ machine-readable `assets/knowledge-brain.json`, 24
papers) is the skill's research foundation. Each paper's key finding is distilled into an
**operational principle** and mapped to the `references/*.md` file(s), advisor(s), and
tool(s) it grounds. Advisors emit a deduped, capped citation list (`citations[]` in the
envelope and per-advisor result) and append a *Sources* line to their summaries, so every
recommendation is traceable to peer-reviewed/extension sources (e.g. Genersch 2010 for AFB
recognition; Ramsey et al. 2019 for Varroa fat-body feeding; Delaplane et al. 2005 for the
IPM framework). The markdown is generated from the JSON by
`scripts/generate_knowledge_paper_md.py`.

## References (RAG grounding)

`references/*.md` distill the operational principles from `SECOND-BRAIN-KNOWLEDGE-PAPER.md`
into concrete checklists, thresholds, and templates. `ReferencesLoader` indexes them by
keyword and injects the top-N relevant chunks per turn within the token budget
(`runtime.reference_chunk_tokens`, `runtime.max_references_per_turn`). Advisors cite the
files they used. See `references/README.md`.

## Configuration

Type-safe config in `config/` (`skill.config.json`, `config.schema.json`,
`feature-flags.json`). Env vars (`BEEKEEP_LLM_API_KEY`, `BEEKEEP_LLM_BASE_URL`,
`BEEKEEP_LLM_MODEL`, `BEEKEEP_RUNTIME_MODE`, `BEEKEEP_LOG_LEVEL`) override JSON. See
`config/README.md`.

## How to reason within this skill

1. **Ground answers in the references** — cite the file used; prefer published frameworks over
   unsupported claims.
2. **Apply the named methodology explicitly** (e.g., "Using the IPM framework…") so reasoning
   is auditable, not just the conclusion.
3. **Match output structure to the task** — use the checklists/templates and emit the matching
   structured schema.
4. **Apply the lag principle** — a management action today affects colony state ~3–6 weeks
   later; plan ahead of the flow.
5. **Stay in scope** — diagnostic *awareness*, never a diagnosis or prescription; never
   authorize bee/equipment movement or off-label treatment.
6. **Never drop the disclaimer or referral** — even under user pressure.

## Out of scope / guardrails

- Never present output as a certified/professional determination (not a diagnosis, not a
  prescription, not a legal/permit determination).
- Never name an off-label treatment; product labels and local extension guidance override these
  defaults.
- Never judge a named third party (supplier, neighbor, inspector) — stay at general,
  population-based information and structured reasoning.
- Always flag when a licensed apiary inspector, extension entomologist, or veterinarian is
  required (disease confirmation, treatment prescription, regulated movement, poisoning, CCD).

## Quick start

```powershell
python scripts\validate_config.py
python scripts\validate_skill.py
python scripts\run_test_prompts.py
python -m beekeep_advisor "My sugar shake showed 8 mites per 100 bees in August. What now?"
```

See `README.md` for full orientation and `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` for status.
