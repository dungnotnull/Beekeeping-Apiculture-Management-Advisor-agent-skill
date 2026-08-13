# /scripts — Automation, validation, seeding & test routines

All scripts are stdlib-only Python (run with `python scripts/<name>.py`) unless noted.
They do not require an LLM API key; the runtime falls back to deterministic rules.

| Script | Purpose |
|---|---|
| `validate_config.py` | Validate `config/skill.config.json` + feature flags against the schema. |
| `validate_skill.py` | Validate `SKILL.md` frontmatter, reference files, and schemas; print a health report. |
| `validate_schemas.py` | Validate every `assets/schemas/*.schema.json` against a meta-check and run sample instances. |
| `seed_knowledge_base.py` | Build/refresh a `references/index.json` keyword index from `SECOND-BRAIN-KNOWLEDGE-PAPER.md` + `references/*.md`. |
| `run_test_prompts.py` | Run the Phase-5 test prompt suite and assert routing/referral/structured-output expectations. |
| `local_setup.ps1` | Windows: verify Python, create a venv (optional), and run all validators. |

Run everything:

```powershell
python scripts/validate_config.py
python scripts/validate_skill.py
python scripts/validate_schemas.py
python scripts/seed_knowledge_base.py
python scripts/run_test_prompts.py
```
