"""Tool tests — deterministic execution + schema validation."""

import unittest
import os as _os
_os.environ.setdefault("BEEKEEP_LOG_LEVEL", "ERROR")

from beekeep_advisor.jsonschema_lite import validate
from beekeep_advisor.tools import (
    DiseaseScreeningTool,
    InspectionChecklistTool,
    ProfessionalReferralTool,
    SeasonalPlanTool,
    VarroaThresholdTool,
)


class TestVarroaThresholdTool(unittest.TestCase):
    def setUp(self):
        self.tool = VarroaThresholdTool()

    def test_schema_has_required(self):
        s = self.tool.schema()
        self.assertEqual(s["required"], ["method", "season"])

    def test_treat_now_late_summer(self):
        rec = self.tool.execute({"method": "sugar_shake", "season": "late_summer_autumn",
                                 "mites_per_100_bees": 8.0, "mites_per_day": None})
        self.assertEqual(rec["decision"], "treat_now")
        self.assertTrue(rec["ipm_plan"])
        self.assertTrue(rec["label_override_note"])
        self.assertIn("rotate_mode_of_action", rec["ipm_plan"][1])

    def test_urgent_acute(self):
        rec = self.tool.execute({"method": "alcohol_wash", "season": "summer",
                                 "mites_per_100_bees": 12.0, "mites_per_day": None})
        self.assertEqual(rec["decision"], "urgent_treat")
        self.assertTrue(rec["professional_referral"])

    def test_no_treatment_below_threshold(self):
        rec = self.tool.execute({"method": "sugar_shake", "season": "spring",
                                 "mites_per_100_bees": 1.0, "mites_per_day": 2})
        self.assertEqual(rec["decision"], "no_treatment_monitor")

    def test_retest_when_no_measurement(self):
        rec = self.tool.execute({"method": "drop_board", "season": "spring"})
        self.assertEqual(rec["decision"], "retest")

    def test_output_matches_schema(self):
        import json
        from pathlib import Path
        schema_path = Path(__file__).resolve().parents[1] / "assets" / "schemas" / "varroa-treatment-recommendation.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8-sig"))
        rec = self.tool.execute({"method": "sugar_shake", "season": "spring",
                                 "mites_per_100_bees": 5.0, "mites_per_day": None, "date": "2026-05-01"})
        validate(rec, schema)


class TestDiseaseScreeningTool(unittest.TestCase):
    def setUp(self):
        self.tool = DiseaseScreeningTool()

    def test_afb_high_likelihood(self):
        note = self.tool.execute({"observed_patterns": ["ropy cappings", "sunken perforated cappings", "foul smell"]})
        self.assertTrue(note["referral_required"])
        top = note["candidate_conditions"][0]
        self.assertIn("Foulbrood", top["condition"])
        self.assertEqual(top["match_likelihood"], "high")
        self.assertTrue(note["immediate_biosecurity"])

    def test_chalkbrood_match(self):
        note = self.tool.execute({"observed_patterns": ["white chalky mummies", "black mummies"]})
        conditions = [c["condition"] for c in note["candidate_conditions"]]
        self.assertIn("Chalkbrood", conditions)

    def test_no_match_still_refers(self):
        note = self.tool.execute({"observed_patterns": ["something odd"]})
        self.assertTrue(note["referral_required"])


class TestInspectionChecklistTool(unittest.TestCase):
    def setUp(self):
        self.tool = InspectionChecklistTool()

    def test_complete_report(self):
        rep = self.tool.execute({
            "hive_id": "H1", "frames_of_bees": 6, "frames_of_brood": 4,
            "eggs_present": True, "honey_frames": 2, "mites_per_100_bees": 1.0,
            "varroa_method": "sugar_shake", "queen_cells": "none",
        })
        self.assertEqual(rep["hive_id"], "H1")
        self.assertEqual(rep["brood"]["pattern_score"], "good")
        self.assertEqual(rep["queen"]["status"], "inferred_from_eggs")
        self.assertTrue(rep["actions"])

    def test_varroa_flag_added(self):
        rep = self.tool.execute({"mites_per_100_bees": 5.0, "varroa_method": "sugar_shake"})
        self.assertTrue(any("varroa_above_threshold" in f for f in rep["health_screen"]["disease_flags"]))

    def test_output_matches_schema(self):
        import json
        from pathlib import Path
        schema_path = Path(__file__).resolve().parents[1] / "assets" / "schemas" / "inspection-report.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8-sig"))
        rep = self.tool.execute({"frames_of_bees": 6, "frames_of_brood": 4, "eggs_present": True, "honey_frames": 3})
        validate(rep, schema)


class TestSeasonalPlanTool(unittest.TestCase):
    def setUp(self):
        self.tool = SeasonalPlanTool()

    def test_northern_plan(self):
        plan = self.tool.execute({"hemisphere": "northern", "climate": "temperate", "current_month": 5})
        self.assertEqual(plan["hemisphere"], "northern")
        self.assertTrue(plan["bands"])
        self.assertTrue(plan["next_immediate_actions"])

    def test_southern_shift(self):
        plan = self.tool.execute({"hemisphere": "southern", "climate": "temperate", "current_month": 11})
        self.assertEqual(plan["hemisphere"], "southern")

    def test_unknown_defaults_assumed(self):
        plan = self.tool.execute({})
        self.assertIn("assumed_region_note", plan)

    def test_output_matches_schema(self):
        import json
        from pathlib import Path
        schema_path = Path(__file__).resolve().parents[1] / "assets" / "schemas" / "seasonal-action-plan.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8-sig"))
        plan = self.tool.execute({"hemisphere": "northern", "climate": "temperate", "current_month": 5})
        validate(plan, schema)


class TestProfessionalReferralTool(unittest.TestCase):
    def setUp(self):
        self.tool = ProfessionalReferralTool()

    def test_referral_on_foulbrood(self):
        res = self.tool.execute({"context_text": "I suspect foulbrood in my hive."})
        self.assertTrue(res["referral_required"])
        self.assertTrue(res["referral_target"])

    def test_no_referral_on_neutral(self):
        res = self.tool.execute({"context_text": "How do I feed syrup?"})
        self.assertFalse(res["referral_required"])


if __name__ == "__main__":
    unittest.main()
