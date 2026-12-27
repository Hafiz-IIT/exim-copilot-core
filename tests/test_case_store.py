import tempfile
import unittest
from pathlib import Path

from case_store import CaseStore
from exim_copilot_core import Case, Recommendation


class CaseStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "cases.sqlite"
        self.store = CaseStore(self.path)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_round_trip_preserves_state_and_hash_chain_but_requires_reverification(self):
        case = Case(
            "case-1", {"invoice", "packing_list"},
            verification_authenticator=lambda verifier: verifier == "reviewer",
        )
        case.add_document("invoice")
        case.add_document("packing_list")
        case.mark_verified(verifier_id="reviewer")
        self.store.save_case(case, now=100.0)
        restored = self.store.load_case(
            "case-1", verification_authenticator=lambda verifier: verifier == "reviewer"
        )
        self.assertEqual(restored.received_documents, {"invoice", "packing_list"})
        self.assertFalse(restored.verification_complete)
        self.assertEqual(restored.recommend(), Recommendation.VERIFY)
        self.assertTrue(self.store.verify_event_chain("case-1")["valid"])
        restored.mark_verified(verifier_id="reviewer")
        self.store.save_case(restored, now=101.0)
        self.assertTrue(self.store.verify_event_chain("case-1")["valid"])

    def test_discrepancy_resolution_event_survives_round_trip_and_requires_reverification(self):
        case = Case(
            "case-resolution", {"invoice"},
            verification_authenticator=lambda verifier: verifier == "reviewer",
        )
        case.add_document("invoice")
        case.add_discrepancy("weight mismatch")
        case.resolve_discrepancy("weight mismatch", resolver_id="reviewer")
        case.mark_verified(verifier_id="reviewer")
        self.store.save_case(case, now=100.0)
        restored = self.store.load_case(
            "case-resolution",
            verification_authenticator=lambda verifier: verifier == "reviewer",
        )
        self.assertEqual(restored.discrepancies, [])
        self.assertIn("discrepancy:resolved:weight mismatch:by:reviewer", restored.events)
        self.assertFalse(restored.verification_complete)
        restored.mark_verified(verifier_id="reviewer")
        self.assertEqual(restored.recommend(), Recommendation.ACT)
        self.assertTrue(self.store.verify_event_chain("case-resolution")["valid"])

    def test_tampered_event_blocks_load(self):
        case = Case("case-2", {"invoice"})
        case.add_document("invoice")
        self.store.save_case(case, now=100.0)
        self.store.db.execute(
            "UPDATE case_events SET event = 'tampered' WHERE case_id = 'case-2' AND sequence = 1"
        )
        with self.assertRaisesRegex(ValueError, "event history"):
            self.store.load_case("case-2")

    def test_tampered_snapshot_blocks_load(self):
        case = Case("case-3", {"invoice"})
        case.add_document("invoice")
        self.store.save_case(case, now=100.0)
        self.store.db.execute(
            "UPDATE cases SET received_documents = '[]' WHERE case_id = 'case-3'"
        )
        with self.assertRaisesRegex(ValueError, "snapshot"):
            self.store.load_case("case-3")

    def test_persisted_event_prefix_cannot_be_rewritten(self):
        case = Case("case-4", {"invoice"})
        case.add_document("invoice")
        self.store.save_case(case, now=100.0)
        case.events[0] = "forged"
        with self.assertRaisesRegex(ValueError, "event history"):
            self.store.save_case(case, now=101.0)

    def test_tampered_snapshot_cannot_be_overwritten_by_save(self):
        case = Case("case-6", {"invoice"})
        case.add_document("invoice")
        self.store.save_case(case, now=100.0)
        self.store.db.execute(
            "UPDATE cases SET received_documents = '[]' WHERE case_id = 'case-6'"
        )
        case.add_discrepancy("weight mismatch")
        with self.assertRaisesRegex(ValueError, "refusing to overwrite"):
            self.store.save_case(case, now=101.0)
        with self.assertRaisesRegex(ValueError, "snapshot"):
            self.store.load_case("case-6")

    def test_new_events_append_and_invalid_timestamps_are_rejected(self):
        case = Case("case-5", {"invoice"})
        case.add_document("invoice")
        self.store.save_case(case, now=100.0)
        case.add_discrepancy("weight mismatch")
        self.store.save_case(case, now=101.0)
        self.assertEqual(self.store.verify_event_chain("case-5")["checked"], 2)
        with self.assertRaises(ValueError):
            self.store.save_case(case, now=float("nan"))


if __name__ == "__main__":
    unittest.main()
