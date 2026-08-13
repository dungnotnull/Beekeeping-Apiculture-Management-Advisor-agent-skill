"""Build/refresh references/index.json — a keyword index over references/*.md.

The index maps each reference file to its top keywords and the methodologies it supports,
derived from SECOND-BRAIN-KNOWLEDGE-PAPER.md grouping. This is a static artifact useful
for debugging RAG retrieval and for external consumers. Stdlib only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from beekeep_advisor.references_loader import ReferencesLoader

# Manual mapping of reference -> methodology (from PROJECT-detail.md §3.2).
METHODOLOGY_MAP = {
    "colony-biology-seasonal-cycle.md": "Honeybee colony biology & superorganism seasonal-cycle theory",
    "hive-inspection-checklist.md": "Standardized hive-inspection assessment methodology",
    "queen-and-brood-pattern-assessment.md": "Brood pattern / queen performance assessment",
    "varroa-ipm-treatment-thresholds.md": "Integrated Pest Management (Varroa destructor)",
    "brood-disease-diagnostic-awareness.md": "Apiary disease-recognition frameworks",
    "swarm-prevention-seasonal-plan.md": "Swarm-prevention & seasonal colony management",
    "nutrition-forage-dearth-feeding.md": "Nutrition / forage-dearth / supplemental feeding",
    "professional-referral-escalation.md": "Professional referral guardrail",
    "glossary.md": "Shared terminology",
}


def main() -> int:
    refs_dir = ROOT / "references"
    loader = ReferencesLoader(refs_dir)
    docs = loader.load()
    index = {
        "generated_from": "scripts/seed_knowledge_base.py",
        "reference_count": len(docs),
        "documents": [],
    }
    for doc in docs:
        top = sorted(doc.terms.items(), key=lambda x: x[1], reverse=True)[:20]
        index["documents"].append({
            "file": doc.filename,
            "title": doc.title,
            "methodology": METHODOLOGY_MAP.get(doc.filename, ""),
            "top_keywords": [k for k, _ in top],
            "term_count": len(doc.terms),
        })
    out = refs_dir / "index.json"
    with out.open("w", encoding="utf-8") as fh:
        json.dump(index, fh, indent=2, ensure_ascii=False)
    print(f"[OK] wrote {out} with {len(docs)} documents")
    for d in index["documents"]:
        print(f"  - {d['file']}: {d['term_count']} terms | {d['methodology']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
