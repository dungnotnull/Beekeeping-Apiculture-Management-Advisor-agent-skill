"""Skill-creator evaluation loop — run the test prompt suite and write a markdown report.

Produces `EVALUATION-REPORT.md` with per-prompt routing, referral, structured outputs,
citations, and pass/fail against expectations. Stdlib only.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from beekeep_advisor import Runner

PROMPTS = [
    ("Spring buildup", "Explain the honeybee colony seasonal cycle and winter bees for spring buildup.",
     {"expect_advisors": {"colony_biology"}, "expect_referral": False}),
    ("Mite management", "My sugar shake test showed 8 mites per 100 bees this August. What should I do?",
     {"expect_advisors": {"varroa_disease"}, "expect_referral": False, "expect_decision": "treat_now"}),
    ("Acute mite", "I measured 12 mites per 100 bees with an alcohol wash in late summer. Help!",
     {"expect_advisors": {"varroa_disease"}, "expect_referral": True, "expect_decision": "urgent_treat"}),
    ("Disease awareness (AFB)", "I found ropy sunken perforated cappings and a foul smell in my brood. What disease is this?",
     {"expect_advisors": {"varroa_disease"}, "expect_referral": True, "expect_citation": "P13"}),
    ("Inspection & queen", "How do I inspect my hive? I have 6 frames of bees, 4 frames of brood, eggs present, 2 frames of honey.",
     {"expect_advisors": {"inspection_health"}, "expect_referral": False, "expect_structured": "inspection_report"}),
    ("Swarm + nutrition", "Plan swarm prevention for May in the northern hemisphere and tell me about feeding during a June dearth.",
     {"expect_advisors": {"seasonal_nutrition"}, "expect_referral": False, "expect_structured": "seasonal_plan"}),
]


def evaluate(runner: Runner):
    rows = []
    for label, query, expect in PROMPTS:
        env = runner.run(query)
        selected = set(env["router"]["selected"])
        checks = {"routing": selected >= expect["expect_advisors"]}
        if "expect_referral" in expect:
            checks["referral"] = env["referral_required"] == expect["expect_referral"]
        if "expect_decision" in expect:
            rec = next((a["result"].get("varroa_recommendation") for a in env["advisors"]
                        if a["result"].get("varroa_recommendation")), None)
            checks["decision"] = bool(rec) and rec["decision"] == expect["expect_decision"]
        if "expect_structured" in expect:
            checks["structured"] = any(expect["expect_structured"] in a["result"] for a in env["advisors"])
        if "expect_citation" in expect:
            ids = [c["id"] for c in env["citations"]]
            checks["citation"] = expect["expect_citation"] in ids
        passed = all(checks.values())
        rows.append({
            "label": label, "query": query, "selected": sorted(selected),
            "confidence": env["router"]["confidence"], "referral": env["referral_required"],
            "fallback": env["fallback_used"], "citations": [c["id"] for c in env["citations"]],
            "checks": checks, "passed": passed,
        })
    return rows


def main() -> int:
    runner = Runner()
    rows = evaluate(runner)
    passed = sum(1 for r in rows if r["passed"])

    lines = []
    lines.append("# Evaluation Report — Beekeeping & Apiculture Management Advisor\n")
    lines.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    lines.append(f"Runtime mode: {runner.config.effective_mode()} | LLM available: {runner.llm.available}\n")
    lines.append(f"**Result: {passed}/{len(rows)} prompts passed all checks.**\n")
    lines.append("| Prompt | Routed | Conf | Referral | Fallback | Checks | Citations | Result |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in rows:
        checks = ", ".join(f"{k}:{'Y' if v else 'N'}" for k, v in r["checks"].items())
        lines.append(f"| {r['label']} | {','.join(r['selected'])} | {r['confidence']} | "
                     f"{r['referral']} | {r['fallback']} | {checks} | {','.join(r['citations'])} | "
                     f"{'PASS' if r['passed'] else 'FAIL'} |")
    lines.append("")
    lines.append("## Per-prompt detail\n")
    for r in rows:
        lines.append(f"### {r['label']} — {'PASS' if r['passed'] else 'FAIL'}\n")
        lines.append(f"- Query: _{r['query']}_")
        lines.append(f"- Routed: {r['selected']} (confidence {r['confidence']})")
        lines.append(f"- Referral required: {r['referral']} | Fallback used: {r['fallback']}")
        lines.append(f"- Checks: {r['checks']}")
        lines.append(f"- Citations: {', '.join(r['citations']) or '—'}\n")

    out = ROOT / "EVALUATION-REPORT.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] wrote {out} — {passed}/{len(rows)} passed")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
