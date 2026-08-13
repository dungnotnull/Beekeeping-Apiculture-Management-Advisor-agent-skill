# Changelog

All notable changes to the Beekeeping & Apiculture Management Advisor are documented here.
This project adheres to [Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-08-10

### Added
- Production-grade registry-based agent skill runtime (`beekeep_advisor/`): chain-of-thought
  router, 4 specialized sub-advisors, 5 deterministic tools, lifecycle hooks, skill registry,
  type-safe config, structured JSON logging, token-budget context manager, bundled JSON-Schema
  validator, RAG references loader, and an OpenAI-compatible LLM client with deterministic
  rules fallback.
- `SKILL.md` with full registry contract (register/resolve/execute/validate) + I/O schemas.
- `config/` (skill.config.json, config.schema.json, feature-flags.json).
- `references/` (9 domain reference files + generated index.json).
- `assets/schemas/` (5 JSON-Schema output contracts) + architecture diagram.
- `RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` + `assets/knowledge-brain.json` (24 papers) wired into
  advisors as traceable citations.
- `scripts/` (validate_config, validate_skill, validate_schemas, seed_knowledge_base,
  generate_knowledge_paper_md, run_test_prompts, run_evaluation, local_setup).
- `tests/` unittest suite (53 tests) covering config, schemas, tools, router, guardrails,
  references, knowledge brain, hooks, LLM fallback, and end-to-end runner.
- Open-source packaging: `pyproject.toml`, `LICENSE` (MIT), `.gitignore`, CLI entry point.

### Quality
- Mandatory standing disclaimer + professional-referral guardrail on every substantive response.
- No placeholders, stubs, or TODOs; 100% functional code; stdlib-only core.
- All validators and 53 unit tests green; 6/6 Phase-5 test prompts pass.
