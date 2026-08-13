"""Phase-5 test prompt suite — asserts routing, referral, and structured-output behavior.

Runs each prompt through the Runner (rules fallback; no LLM required) and checks
expectations. Exits non-zero if any assertion fails. Stdlib only.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from beekeep_advisor import Runner


TESTS = [
    {
        "id": "spring_buildup",
        "query": "Explain the honeybee colony seasonal cycle and winter bees for spring buildup.",
        "expect_advisors": {"colony_biology"},
        "expect_referral": False,
    },
    {
        "id": "mite_management",
        "query": "My sugar shake test showed 8 mites per 100 bees this August. What should I do?",
        "expect_advisors": {"varroa_disease"},
        "expect_referral": False,
        "expect_structured": "varroa_recommendation",
        "expect_decision": "treat_now",
    },
    {
        "id": "acute_mite",
        "query": "I measured 12 mites per 100 bees with an alcohol wash in late summer. Help!",
        "expect_advisors": {"varroa_disease"},
        "expect_referral": True,
        "expect_structured": "varroa_recommendation",
        "expect_decision": "urgent_treat",
    },
    {
        "id": "disease_awareness",
        "query": "I found ropy sunken perforated cappings and a foul smell in my brood. What disease is this?",
        "expect_advisors": {"varroa_disease"},
        "expect_referral": True,
        "expect_structured": "disease_screening_note",
    },
    {
        "id": "inspection",
        "query": "How do I inspect my hive? I have 6 frames of bees, 4 frames of brood, eggs present, 2 frames of honey.",
        "expect_advisors": {"inspection_health"},
        "expect_structured": "inspection_report",
    },
    {
        "id": "swarm_nutrition",
        "query": "Plan swarm prevention for May in the northern hemisphere and tell me about feeding during a June dearth.",
        "expect_advisors": {"seasonal_nutrition"},
        "expect_referral": False,
        "expect_structured": "seasonal_plan",
    },
]


def main() -> int:
    runner = Runner()
    failures = []
    for t in TESTS:
        env = runner.run(t["query"])
        selected = set(env["router"]["selected"])
        ok = selected >= t["expect_advisors"]
        if t.get("expect_referral") is not None:
            ok = ok and (env["referral_required"] == t["expect_referral"])
        structured_key = t.get("expect_structured")
        if structured_key:
            found = any(structured_key in a["result"] for a in env["advisors"])
            ok = ok and found
        if t.get("expect_decision"):
            rec = next((a["result"].get("varroa_recommendation") for a in env["advisors"]
                        if a["result"].get("varroa_recommendation")), None)
            ok = ok and bool(rec) and rec["decision"] == t["expect_decision"]
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {t['id']}: routed={sorted(selected)} referral={env['referral_required']}")
        if not ok:
            failures.append(t["id"])
            print(f"        expected advisors>={t['expect_advisors']} referral={t.get('expect_referral')}")
            print(f"        got referral={env['referral_required']}")
            if structured_key:
                keys = [list(a["result"].keys()) for a in env["advisors"]]
                print(f"        advisor result keys={keys}")
    if failures:
        print(f"\n[FAIL] {len(failures)} test(s) failed: {failures}")
        return 1
    print(f"\n[OK] all {len(TESTS)} test prompts passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
