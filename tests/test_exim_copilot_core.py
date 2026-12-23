import unittest

from exim_copilot_core import Case, Recommendation


class CopilotCoreTests(unittest.TestCase):
    def test_missing_document_asks(self):
        case = Case("x", {"invoice", "packing_list"})
        case.add_document("invoice")
        self.assertEqual(case.recommend(), Recommendation.ASK)

    def test_complete_but_unverified_verifies(self):
        case = Case("x", {"invoice"})
        case.add_document("invoice")
        self.assertEqual(case.recommend(), Recommendation.VERIFY)

    def test_verified_clean_case_acts(self):
        case = Case("x", {"invoice"})
        case.add_document("invoice")
        case.mark_verified()
        self.assertEqual(case.recommend(), Recommendation.ACT)

    def test_cannot_mark_verified_with_missing_documents_or_discrepancies(self):
        missing = Case("x", {"invoice", "packing_list"})
        missing.add_document("invoice")
        with self.assertRaisesRegex(ValueError, "documents are missing"):
            missing.mark_verified()

        conflict = Case("y", {"invoice"})
        conflict.add_document("invoice")
        conflict.add_discrepancy("weight mismatch")
        with self.assertRaisesRegex(ValueError, "discrepancies remain"):
            conflict.mark_verified()

    def test_invalid_case_and_document_values_are_rejected(self):
        with self.assertRaises(ValueError):
            Case(" ", {"invoice"})
        case = Case("x", {"invoice"})
        with self.assertRaises(ValueError):
            case.add_document(" ")

    def test_high_risk_discrepancy_escalates(self):
        case = Case("x", {"invoice"}, high_risk=True)
        case.add_document("invoice")
        case.add_discrepancy("weight mismatch")
        self.assertEqual(case.recommend(), Recommendation.ESCALATE)


if __name__ == "__main__":
    unittest.main()
