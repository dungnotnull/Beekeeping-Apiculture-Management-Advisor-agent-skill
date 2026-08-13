"""Config + jsonschema_lite tests."""

import unittest
import os as _os
_os.environ.setdefault("BEEKEEP_LOG_LEVEL", "ERROR")

from beekeep_advisor.config import load_config
from beekeep_advisor.jsonschema_lite import validate, collect_errors
from beekeep_advisor.errors import ValidationError


class TestConfig(unittest.TestCase):
    def test_loads_and_validates(self):
        cfg = load_config()
        self.assertEqual(cfg.skill.name, "beekeeping-apiculture-advisor")
        self.assertEqual(cfg.skill.version, "1.0.0")
        self.assertTrue(cfg.skill.disclaimer_required)
        self.assertIn(cfg.runtime.mode, {"auto", "llm", "rules", "dry_run"})

    def test_effective_mode_rules_without_key(self):
        cfg = load_config()
        self.assertEqual(cfg.effective_mode(), "rules")

    def test_feature_flags_present(self):
        cfg = load_config()
        self.assertTrue(cfg.feature_flags.professional_referral_guardrail)
        self.assertTrue(cfg.feature_flags.rag_grounding)


class TestJsonSchemaLite(unittest.TestCase):
    def test_valid_object(self):
        schema = {
            "type": "object", "additionalProperties": False,
            "required": ["a"],
            "properties": {"a": {"type": "integer", "minimum": 0}, "b": {"type": ["string", "null"]}},
        }
        validate({"a": 1, "b": None}, schema)  # should not raise

    def test_missing_required(self):
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "integer"}}}
        with self.assertRaises(ValidationError):
            validate({}, schema)

    def test_wrong_type(self):
        schema = {"type": "object", "properties": {"a": {"type": "integer"}}}
        errors = collect_errors({"a": "x"}, schema)
        self.assertTrue(errors)

    def test_enum_and_const(self):
        schema = {"type": "string", "enum": ["a", "b"]}
        validate("a", schema)
        with self.assertRaises(ValidationError):
            validate("c", schema)
        const_schema = {"type": "string", "const": "beekeeping-apiculture-advisor"}
        validate("beekeeping-apiculture-advisor", const_schema)
        with self.assertRaises(ValidationError):
            validate("other", const_schema)

    def test_additional_properties_rejected(self):
        schema = {"type": "object", "additionalProperties": False,
                  "properties": {"a": {"type": "integer"}}}
        with self.assertRaises(ValidationError):
            validate({"a": 1, "x": 2}, schema)

    def test_nested_array_items(self):
        schema = {"type": "array", "items": {"type": "integer", "minimum": 0}}
        validate([1, 2, 3], schema)
        with self.assertRaises(ValidationError):
            validate([1, -2], schema)


if __name__ == "__main__":
    unittest.main()
