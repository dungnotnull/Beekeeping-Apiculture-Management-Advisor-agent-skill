"""Validate the skill package: SKILL.md frontmatter, references, schemas, and runtime import.

Prints a health report and exits non-zero if any required component is missing/broken.
Stdlib only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REQUIRED_REFS = [
    "colony-biology-seasonal-cycle.md",
    "hive-inspection-checklist.md",
    "queen-and-brood-pattern-assessment.md",
    "varroa-ipm-treatment-thresholds.md",
    "brood-disease-diagnostic-awareness.md",
    "swarm-prevention-seasonal-plan.md",
    "nutrition-forage-dearth-feeding.md",
    "professional-referral-escalation.md",
    "glossary.md",
]
REQUIRED_SCHEMAS = [
    "advisor-response.schema.json",
    "inspection-report.schema.json",
    "varroa-treatment-recommendation.schema.json",
    "seasonal-action-plan.schema.json",
    "disease-screening-note.schema.json",
]


def check_skill_md() -> list:
    errors = []
    path = ROOT / "SKILL.md"
    if not path.exists():
        errors.append("SKILL.md missing")
        return errors
    text = path.read_text(encoding="utf-8-sig")
    if not text.startswith("---"):
        errors.append("SKILL.md missing YAML frontmatter opener '---'")
    m = re.search(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        errors.append("SKILL.md frontmatter block not closed")
        return errors
    fm = m.group(1)
    for key in ("name:", "description:"):
        if key not in fm:
            errors.append(f"SKILL.md frontmatter missing '{key}'")
    if "beekeeping-apiculture-advisor" not in fm:
        errors.append("SKILL.md frontmatter name does not match skill id")
    body = text[m.end():]
    for section in ("## Registry contract", "## Sub-advisors", "## Tools", "## Hooks"):
        if section not in body:
            errors.append(f"SKILL.md missing section: {section}")
    if "disclaimer" not in body.lower():
        errors.append("SKILL.md missing disclaimer")
        if section not in body:
            errors.append(f"SKILL.md missing section: {section}")
    return errors


def main() -> int:
    errors: list = []
    errors += check_skill_md()

    refs_dir = ROOT / "references"
    for ref in REQUIRED_REFS:
        if not (refs_dir / ref).exists():
            errors.append(f"missing reference: references/{ref}")

    schema_dir = ROOT / "assets" / "schemas"
    for sch in REQUIRED_SCHEMAS:
        if not (schema_dir / sch).exists():
            errors.append(f"missing schema: assets/schemas/{sch}")

    # Knowledge brain.
    kb_path = ROOT / "assets" / "knowledge-brain.json"
    if not kb_path.exists():
        errors.append("missing assets/knowledge-brain.json")
    else:
        import json as _json
        try:
            kb = _json.loads(kb_path.read_text(encoding="utf-8-sig"))
            if len(kb.get("papers", [])) < 20:
                errors.append(f"knowledge-brain.json has <20 papers ({len(kb.get('papers', []))})")
        except Exception as exc:
            errors.append(f"knowledge-brain.json invalid: {exc}")
    if not (ROOT / "RESEARCH-PAPER-KNOWLEDGE-BRAIN.md").exists():
        errors.append("missing RESEARCH-PAPER-KNOWLEDGE-BRAIN.md")

    # Tests present.
    tests_dir = ROOT / "tests"
    test_files = list(tests_dir.glob("test_*.py")) if tests_dir.exists() else []
    if len(test_files) < 4:
        errors.append(f"expected >=4 test modules in tests/, found {len(test_files)}")

    # Runtime import + registry wiring.
    try:
        from beekeep_advisor import Runner
        r = Runner()
        advisors = r.list_advisors()
        tools = [t["function"]["name"] for t in r.tool_definitions()]
        expected_advisors = {"colony_biology", "inspection_health", "varroa_disease", "seasonal_nutrition"}
        if set(advisors) != expected_advisors:
            errors.append(f"advisors mismatch: {advisors}")
        expected_tools = {"inspection_checklist", "varroa_threshold", "seasonal_plan", "disease_screening", "professional_referral"}
        if set(tools) != expected_tools:
            errors.append(f"tools mismatch: {tools}")
    except Exception as exc:
        errors.append(f"runtime import/wiring failed: {exc}")

    if errors:
        print("[FAIL] skill validation errors:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("[OK] SKILL.md frontmatter + sections present")
    print(f"[OK] {len(REQUIRED_REFS)} reference files present")
    print(f"[OK] knowledge brain present (>=20 papers)")
    print(f"[OK] {len(REQUIRED_SCHEMAS)} schema files present")
    print(f"[OK] {len(test_files)} test modules present")
    print(f"[OK] runtime imports; advisors={sorted(advisors)}")
    print(f"[OK] tools={sorted(tools)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
