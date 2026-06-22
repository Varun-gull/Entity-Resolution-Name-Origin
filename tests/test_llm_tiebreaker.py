import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from src.name_origin.evaluate_week7 import build_report
from src.name_origin.llm_tiebreaker import is_gray_zone, review_pair


class LlmTiebreakerTest(unittest.TestCase):
    def test_gray_zone_bounds(self):
        self.assertFalse(is_gray_zone(0.70))
        self.assertTrue(is_gray_zone(0.74))
        self.assertTrue(is_gray_zone(0.82))
        self.assertTrue(is_gray_zone(0.88))
        self.assertFalse(is_gray_zone(0.91))

    def test_non_gray_pair_is_not_escalated(self):
        decision = review_pair("John Smith", "Jane Smith", log_path=None, use_ollama=False)

        self.assertFalse(decision.escalated)
        self.assertFalse(decision.decision)

    def test_gray_pair_logs_escalation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "escalations.jsonl"
            decision = review_pair("Rebecca Hall", "Rachel Hall", log_path=log_path, use_ollama=False)

            self.assertTrue(decision.escalated)
            self.assertEqual(decision.reviewer, "deterministic")
            self.assertTrue(log_path.exists())
            record = json.loads(log_path.read_text(encoding="utf-8").strip())
            self.assertEqual(record["name_a"], "Rebecca Hall")
            self.assertEqual(record["name_b"], "Rachel Hall")
            self.assertIn("latency_ms", record)
            self.assertEqual(record["estimated_cost_usd"], 0.0)
            self.assertEqual(record["model"], "local_rules")

    def test_gray_pair_can_use_local_ollama(self):
        with patch(
            "src.name_origin.llm_tiebreaker._ollama_tiebreak",
            return_value=(True, 0.91, "Local model accepted the structural similarity.", ["rule evidence"]),
        ):
            decision = review_pair("Rebecca Hall", "Rachel Hall", log_path=None, use_ollama=True)

        self.assertTrue(decision.escalated)
        self.assertTrue(decision.decision)
        self.assertEqual(decision.reviewer, "ollama")
        self.assertEqual(decision.model, "qwen2.5-coder:7b")
        self.assertIn("Local LLM evidence: rule evidence", decision.evidence)

    def test_ollama_failure_falls_back_to_deterministic_review(self):
        with patch("src.name_origin.llm_tiebreaker._ollama_tiebreak", side_effect=OSError("offline")):
            decision = review_pair("Rebecca Hall", "Rachel Hall", log_path=None, use_ollama=True)

        self.assertTrue(decision.escalated)
        self.assertEqual(decision.reviewer, "deterministic")
        self.assertEqual(decision.model, "local_rules")

    def test_week7_report_contains_required_sections(self):
        report = build_report()

        self.assertIn("Gray-Zone Band", report)
        self.assertIn("Escalation Logging", report)
        self.assertIn("Sample Explanations", report)


if __name__ == "__main__":
    unittest.main()
