import json
import unittest
from pathlib import Path

from exim_copilot_core import Case, Recommendation

FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "real_world_redacted_cases.json"
)


class RealWorldCaseWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_all_real_world_cases_fail_closed(self):
        self.assertEqual(len(self.data["cases"]), 5)
        for item in self.data["cases"]:
            with self.subTest(case_id=item["case_id"]):
                case = Case(
                    item["case_id"],
                    set(item["required_documents"]),
                    received_documents=set(item["received_documents"]),
                    discrepancies=list(item["discrepancies"]),
                    high_risk=item["high_risk"],
                    verification_authenticator=lambda verifier_id: verifier_id == "reviewer",
                )
                self.assertEqual(case.recommend(), Recommendation.ESCALATE)
                self.assertTrue(case.missing_documents)
                self.assertTrue(case.discrepancies)
                self.assertEqual(case.recommend().value, item["expected_recommendation"])
                with self.assertRaises(ValueError):
                    case.mark_verified(verifier_id="reviewer")

    def test_real_world_fixtures_are_not_gold_labels(self):
        for item in self.data["cases"]:
            with self.subTest(case_id=item["case_id"]):
                self.assertEqual(item["label_status"], "provisional_not_gold")
                self.assertTrue(item["high_risk"])
                self.assertGreater(len(item["discrepancies"]), 0)


if __name__ == "__main__":
    unittest.main()
