import unittest

from exim_copilot_core import Case, Recommendation


def make_case(case_id, required_documents, **kwargs):
    kwargs.setdefault("verification_authenticator", lambda verifier_id: verifier_id == "reviewer")
    return Case(case_id, required_documents, **kwargs)


class CopilotCoreTests(unittest.TestCase):
    def test_missing_document_asks(self):
        case = make_case("x", {"invoice", "packing_list"})
        case.add_document("invoice")
        self.assertEqual(case.recommend(), Recommendation.ASK)

    def test_complete_but_unverified_verifies(self):
        case = Case("x", {"invoice"})
        case.add_document("invoice")
        self.assertEqual(case.recommend(), Recommendation.VERIFY)

    def test_verified_clean_case_acts(self):
        case = make_case("x", {"invoice"})
        case.add_document("invoice")
        case.mark_verified(verifier_id="reviewer")
        self.assertEqual(case.recommend(), Recommendation.ACT)

    def test_cannot_mark_verified_with_missing_documents_or_discrepancies(self):
        missing = make_case("x", {"invoice", "packing_list"})
        missing.add_document("invoice")
        with self.assertRaisesRegex(ValueError, "documents are missing"):
            missing.mark_verified(verifier_id="reviewer")

        conflict = make_case("y", {"invoice"})
        conflict.add_document("invoice")
        conflict.add_discrepancy("weight mismatch")
        with self.assertRaisesRegex(ValueError, "discrepancies remain"):
            conflict.mark_verified(verifier_id="reviewer")

    def test_new_document_invalidates_previous_verification(self):
        case = make_case("x", {"invoice", "packing_list"})
        case.add_document("invoice")
        # Complete the case and verify it, then add a new evidence item.
        case.add_document("packing_list")
        case.mark_verified(verifier_id="reviewer")
        self.assertTrue(case.verification_complete)
        case.add_document("declaration")
        self.assertFalse(case.verification_complete)
        self.assertEqual(case.recommend(), Recommendation.VERIFY)
        self.assertIn("verification:invalidated:document_added", case.events)

    def test_new_discrepancy_invalidates_previous_verification(self):
        case = make_case("x", {"invoice"})
        case.add_document("invoice")
        case.mark_verified(verifier_id="reviewer")
        case.add_discrepancy("weight mismatch")
        self.assertFalse(case.verification_complete)
        self.assertEqual(case.recommend(), Recommendation.VERIFY)
        self.assertIn("verification:invalidated:discrepancy_added", case.events)

    def test_discrepancy_resolution_requires_authenticated_reviewer_and_is_audited(self):
        case = make_case("x", {"invoice"})
        case.add_document("invoice")
        case.add_discrepancy("weight mismatch")
        with self.assertRaisesRegex(PermissionError, "not authenticated"):
            case.resolve_discrepancy("weight mismatch", resolver_id="attacker")
        with self.assertRaisesRegex(ValueError, "not open"):
            case.resolve_discrepancy("missing discrepancy", resolver_id="reviewer")
        case.resolve_discrepancy("weight mismatch", resolver_id="reviewer")
        self.assertEqual(case.discrepancies, [])
        self.assertIn("discrepancy:resolved:weight mismatch:by:reviewer", case.events)
        self.assertFalse(case.verification_complete)
        case.mark_verified(verifier_id="reviewer")
        self.assertEqual(case.recommend(), Recommendation.ACT)

    def test_invalid_case_and_document_values_are_rejected(self):
        with self.assertRaises(ValueError):
            Case(" ", {"invoice"})
        case = Case("x", {"invoice"})
        with self.assertRaises(ValueError):
            case.add_document(" ")

    def test_constructor_detaches_mutable_input_collections(self):
        required = {"invoice"}
        received = set()
        discrepancies = []
        events = []
        case = make_case(
            "x", required, received_documents=received,
            discrepancies=discrepancies, events=events,
        )
        required.add("packing_list")
        received.add("declaration")
        discrepancies.append("external mutation")
        events.append("external mutation")
        self.assertEqual(case.required_documents, {"invoice"})
        self.assertEqual(case.received_documents, set())
        self.assertEqual(case.discrepancies, [])
        self.assertEqual(case.events, [])

    def test_high_risk_discrepancy_escalates(self):
        case = Case("x", {"invoice"}, high_risk=True)
        case.add_document("invoice")
        case.add_discrepancy("weight mismatch")
        self.assertEqual(case.recommend(), Recommendation.ESCALATE)

    def test_verification_fails_closed_without_authenticator(self):
        case = Case("x", {"invoice"})
        case.add_document("invoice")
        with self.assertRaisesRegex(PermissionError, "no trusted verification authenticator"):
            case.mark_verified(verifier_id="reviewer")

    def test_verification_rejects_untrusted_reviewer(self):
        case = Case("x", {"invoice"}, verification_authenticator=lambda verifier_id: False)
        case.add_document("invoice")
        with self.assertRaisesRegex(PermissionError, "not authenticated"):
            case.mark_verified(verifier_id="attacker")

    def test_verification_state_cannot_be_set_directly(self):
        case = make_case("x", {"invoice"})
        with self.assertRaises(AttributeError):
            case.verification_complete = True


if __name__ == "__main__":
    unittest.main()
