# Beekeeping & Apiculture Management Advisor

> Evidence-based hive management guidance grounded in apiculture science — a production-grade,
> registry-based agent skill with a deterministic runtime (no LLM key required to run).

**Category:** Apiculture / Entomology (Disclaimer Required)

> **Disclaimer:** This skill provides general, educational, and analytical information only.
> It is **not** a substitute for advice from a licensed apiary inspector, extension
> entomologist, or veterinarian. Disease diagnosis/treatment, product use, hive placement,
> and colony registration are regulated locally — verify with your local authority.

## Overview

A skill supporting hobbyist and small-scale beekeepers in managing honeybee colonies,
grounded in established apiculture science (bee biology, colony-health management, Varroa
IPM). It is implemented as a **modular skill-registry runtime** (`beekeep_advisor/`):
a chain-of-thought router dispatches to specialized sub-advisors that ground their answers
in `/references`, invoke deterministic `/tools`, and emit schema-validated structured
output — with lifecycle hooks, type-safe config, structured logging, and an LLM client that
gracefully falls back to deterministic rules so the skill never hard-fails.

## Core capabilities

- Explain honeybee colony biology and seasonal colony-development cycles
- Standardized hive-inspection methodology + queen/brood-pattern assessment
- Varroa destructor IPM treatment-threshold decisioning
- Brood-disease diagnostic-awareness (AFB/EFB/chalkbrood/SBV/Nosema) — awareness, not diagnosis
- Swarm-prevention and seasonal colony-management planning
- Nutrition / forage-dearth / supplemental-feeding guidance
- Mandatory professional-referral escalation on disease/treatment/movement triggers

## Architecture

```
User query -> Runner -> [hooks] -> ContextManager -> ChainOfThoughtRouter
  -> Sub-advisors (colony_biology | inspection_health | varroa_disease | seasonal_nutrition)
     -> ReferencesLoader (RAG) + ToolRegistry + LLMClient(+rules fallback) + GuardrailEngine
  -> aggregate -> SchemaValidator -> AdvisorResponse envelope (+ disclaimer/referral)
```

See `assets/diagrams/agent-architecture.md` and `SKILL.md` for the full registry contract.

## Project layout

| Path | Purpose |
|---|---|
| `SKILL.md` | Skill entry: frontmatter + registry contract, advisors, tools, hooks, I/O schemas |
| `beekeep_advisor/` | Runtime package (config, router, advisors, tools, hooks, LLM client, runner) |
| `config/` | Type-safe config: `skill.config.json`, `config.schema.json`, `feature-flags.json` |
| `references/` | 9 domain reference files (RAG grounding) + `index.json` |
| `assets/schemas/` | 5 JSON-Schema output contracts |
| `assets/diagrams/` | Agent architecture diagram |
| `scripts/` | Validators, knowledge-base seeder, test-prompt suite, local setup |
| `CLAUDE.md` | Operating instructions for Claude when building/running this skill |
| `PROJECT-detail.md` | Functional & technical specification |
| `SECOND-BRAIN-KNOWLEDGE-PAPER.md` | Original curated research reading list |
| `RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` | 24-paper research brain (human-readable, applied mapping) |
| `assets/knowledge-brain.json` | Machine-readable knowledge brain (source of truth for citations) |
| `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` | Phase status (100% complete) |
| `tests/` | Unittest suite (53 tests) |
| `pyproject.toml` / `LICENSE` / `CHANGELOG.md` | Open-source packaging & metadata |
| `EVALUATION-REPORT.md` | Generated skill-creator evaluation report |

## Quick start

```powershell
# Validate everything (stdlib only; no LLM key needed)
python scripts\validate_config.py
python scripts\validate_skill.py
python scripts\validate_schemas.py
python scripts\seed_knowledge_base.py
python scripts\run_test_prompts.py

# Ask a question
python -m beekeep_advisor "My sugar shake showed 8 mites per 100 bees in August. What now?"
python -m beekeep_advisor "I found ropy sunken perforated cappings. What disease is this?" --summary
python -m beekeep_advisor --advisors
python -m beekeep_advisor --tools
```

## Research grounding & citations

`RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` (24 papers, rendered from `assets/knowledge-brain.json`)
grounds every recommendation in peer-reviewed/extension science. Advisors emit traceable
`citations[]` (e.g. Genersch 2010 for AFB, Ramsey et al. 2019 for Varroa fat-body feeding,
Delaplane et al. 2005 for IPM) and append a *Sources* line to summaries.

## Testing

```powershell
python -m unittest discover -s tests      # 53 unit tests
python scripts/run_evaluation.py          # writes EVALUATION-REPORT.md
```

## Optional LLM integration

Set environment variables to enable richer prose (the runtime falls back to deterministic
rules otherwise):

```powershell
$env:BEEKEEP_LLM_API_KEY = "sk-..."
$env:BEEKEEP_LLM_BASE_URL = "https://api.openai.com/v1"
$env:BEEKEEP_LLM_MODEL = "gpt-4o-mini"
```

## Dependencies

The core runtime is **stdlib-only**. See `requirements.txt` for optional enhancements
(httpx, jsonschema, python-json-logger).

## Status

Built and validated. All phases complete — see `PROJECT-DEVELOPMENT-PHASE-TRACKING.md`.
