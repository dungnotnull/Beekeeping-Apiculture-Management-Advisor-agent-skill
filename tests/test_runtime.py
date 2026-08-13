"""Router, guardrails, references, knowledge brain, hooks, LLM-fallback tests."""

import unittest
import os as _os
_os.environ.setdefault("BEEKEEP_LOG_LEVEL", "ERROR")
from pathlib import Path

from beekeep_advisor.config import load_config
from beekeep_advisor.context import estimate_tokens, ContextManager, TurnBudget
from beekeep_advisor.guardrails import GuardrailEngine
from beekeep_advisor.hooks import HookRegistry
from beekeep_advisor.knowledge_brain import KnowledgeBrain
from beekeep_advisor.llm_client import ChatMessage, LLMClient
from beekeep_advisor.references_loader import ReferencesLoader
from beekeep_advisor.registry import SkillRegistry
from beekeep_advisor.router import ChainOfThoughtRouter

ROOT = Path(__file__).resolve().parents[1]


class TestRouter(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config()
        from beekeep_advisor import Runner
        self.runner = Runner(self.cfg)

    def test_routes_varroa(self):
        d = self.runner.router.route("varroa mites 8 per 100 bees")
        self.assertIn("varroa_disease", d.selected)
        self.assertGreater(d.confidence, 0)

    def test_routes_inspection(self):
        d = self.runner.router.route("how do I inspect my hive and assess the queen")
        self.assertIn("inspection_health", d.selected)

    def test_general_route_fallback(self):
        d = self.runner.router.route("tell me about bees")
        self.assertTrue(d.selected)  # never empty


class TestGuardrails(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config()
        self.eng = GuardrailEngine(self.cfg)

    def test_disclaimer_always_present(self):
        g = self.eng.evaluate("how do I feed syrup")
        self.assertIn("not professional advice", g.disclaimer.lower())

    def test_referral_on_disease(self):
        g = self.eng.evaluate("I found ropy cappings, maybe AFB")
        self.assertTrue(g.referral_required)
        self.assertTrue(g.referral_target)

    def test_apply_appends_disclaimer(self):
        g = self.eng.evaluate("feed syrup")
        out = self.eng.apply("Feed 1:1 syrup.", g)
        self.assertIn("Disclaimer", out)


class TestReferencesLoader(unittest.TestCase):
    def setUp(self):
        self.loader = ReferencesLoader(ROOT / "references")

    def test_loads_docs(self):
        docs = self.loader.load()
        self.assertGreaterEqual(len(docs), 9)

    def test_retrieve_varroa(self):
        docs = self.loader.retrieve("varroa mite threshold", max_refs=4)
        names = [d.filename for d in docs]
        self.assertIn("varroa-ipm-treatment-thresholds.md", names)

    def test_retrieve_respects_cap(self):
        budget = TurnBudget(max_context_tokens=10000, max_output_tokens=1000)
        docs = self.loader.retrieve("disease brood foulbrood", budget=budget, max_refs=2, chunk_tokens=500)
        self.assertLessEqual(len(docs), 2)


class TestKnowledgeBrain(unittest.TestCase):
    def setUp(self):
        self.kb = KnowledgeBrain(ROOT / "assets" / "knowledge-brain.json")

    def test_loads_24_papers(self):
        papers = self.kb.load()
        self.assertEqual(len(papers), 24)

    def test_for_references(self):
        papers = self.kb.for_references(["varroa-ipm-treatment-thresholds.md"])
        ids = [p.id for p in papers]
        self.assertIn("P04", ids)
        self.assertIn("P15", ids)

    def test_for_advisor(self):
        papers = self.kb.for_advisor("varroa_disease")
        self.assertTrue(papers)

    def test_citation_format(self):
        p = self.kb.get("P13")
        self.assertIn("Genersch", p.citation)
        self.assertIn("American Foulbrood", p.full_citation)


class TestHooks(unittest.TestCase):
    def test_emit_and_memory_sink(self):
        reg = HookRegistry(emit_events=True, sinks=("memory",))
        reg.emit("on_skill_enter", query="hi")
        self.assertEqual(len(reg.event_log), 1)
        self.assertEqual(reg.event_log[0]["event"], "on_skill_enter")

    def test_handler_failure_isolated(self):
        reg = HookRegistry(emit_events=True, sinks=())

        def bad(evt):
            raise RuntimeError("boom")
        reg.register("on_skill_exit", bad)
        reg.emit("on_skill_exit")  # must not raise
        self.assertTrue(True)


class TestLLMClientFallback(unittest.TestCase):
    def test_unavailable_returns_fallback(self):
        cfg = load_config().llm
        client = LLMClient(cfg)
        self.assertFalse(client.available)
        out = client.complete([ChatMessage("user", "hi")], fallback_text="FALLBACK")
        self.assertEqual(out, "FALLBACK")


class TestContextAndTokens(unittest.TestCase):
    def test_estimate_tokens(self):
        self.assertGreater(estimate_tokens("a" * 100), 0)

    def test_budget_caps_references(self):
        b = TurnBudget(max_context_tokens=700, max_output_tokens=100)
        # Each add_reference reserves ~chunk tokens; small budget caps injection.
        added = b.add_reference("x" * 4000, max_refs=5)
        self.assertFalse(added)

    def test_history_bounded(self):
        cfg = load_config()
        cm = ContextManager(cfg)
        for i in range(20):
            cm.record_turn(f"q{i}", f"r{i}")
        self.assertLessEqual(len(cm.history), 12)


if __name__ == "__main__":
    unittest.main()
