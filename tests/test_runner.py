"""End-to-end runner tests — routing, referral, structured outputs, citations, schema."""

import json
import unittest
import os as _os
_os.environ.setdefault("BEEKEEP_LOG_LEVEL", "ERROR")
from pathlib import Path

from beekeep_advisor import Runner
from beekeep_advisor.jsonschema_lite import validate

ROOT = Path(__file__).resolve().parents[1]


class TestRunnerEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = Runner()

    def test_envelope_schema_valid(self):
        env = self.runner.run("My sugar shake showed 8 mites per 100 bees in August.")
        schema = json.loads((ROOT / "assets" / "schemas" / "advisor-response.schema.json").read_text(encoding="utf-8-sig"))
        validate(env, schema)

    def test_varroa_structured_output(self):
        env = self.runner.run("alcohol wash 12 mites per 100 bees late summer")
        self.assertTrue(env["referral_required"])
        rec = env["advisors"][0]["result"]["varroa_recommendation"]
        self.assertEqual(rec["decision"], "urgent_treat")

    def test_disease_referral_and_citations(self):
        env = self.runner.run("I found ropy sunken perforated cappings and a foul smell.")
        self.assertTrue(env["referral_required"])
        self.assertTrue(env["citations"])
        ids = [c["id"] for c in env["citations"]]
        self.assertIn("P13", ids)  # Genersch AFB

    def test_inspection_report_built(self):
        env = self.runner.run("inspect hive: 6 frames of bees, 4 frames of brood, eggs present, 2 frames honey")
        ar = env["advisors"][0]["result"]
        self.assertIn("inspection_report", ar)
        self.assertEqual(ar["inspection_report"]["queen"]["status"], "inferred_from_eggs")

    def test_disclaimer_present(self):
        env = self.runner.run("explain the seasonal cycle")
        self.assertIn("not professional advice", env["disclaimer"].lower())
        self.assertIn("not professional advice", env["output"]["summary"].lower())

    def test_advisors_and_tools_listed(self):
        self.assertEqual(set(self.runner.list_advisors()),
                         {"colony_biology", "inspection_health", "varroa_disease", "seasonal_nutrition"})
        self.assertEqual(len(self.runner.tool_definitions()), 5)

    def test_empty_query_raises_graceful(self):
        from beekeep_advisor.errors import BeekeepError
        with self.assertRaises(BeekeepError):
            self.runner.run("   ")


if __name__ == "__main__":
    unittest.main()
