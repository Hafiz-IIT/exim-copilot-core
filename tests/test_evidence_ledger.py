import unittest

from evidence_ledger import FieldEvidence, reconcile_case, reconcile_field


def record(evidence_id, document_id, digest, value, field="net_weight_kg"):
    return FieldEvidence(
        evidence_id=evidence_id, case_id="case-1", document_id=document_id,
        document_type=document_id, field_name=field, value=value,
        source_sha256=digest, page=1, evidence_span=f"Observed {value}",
        extractor="tesseract-ocr", extraction_confidence=0.91,
    )


class EvidenceLedgerTests(unittest.TestCase):
    A = "a" * 64
    B = "b" * 64

    def test_agreement_requires_two_distinct_source_hashes(self):
        result = reconcile_field([record("e1", "invoice", self.A, "60,000.00"),
                                  record("e2", "packing", self.B, "60000")], "net_weight_kg")
        self.assertEqual(result["status"], "AGREES")
        self.assertEqual(result["distinct_source_count"], 2)

    def test_same_hash_is_not_counted_as_independent_support(self):
        result = reconcile_field([record("e1", "invoice", self.A, "60000"),
                                  record("e2", "copy", self.A, "60000")], "net_weight_kg")
        self.assertEqual(result["status"], "DUPLICATE_SOURCE")
        self.assertEqual(result["distinct_source_count"], 1)

    def test_conflicting_distinct_sources_are_flagged(self):
        result = reconcile_field([record("e1", "invoice", self.A, "60000"),
                                  record("e2", "packing", self.B, "61000")], "net_weight_kg")
        self.assertEqual(result["status"], "CONFLICT")

    def test_conflicting_extractions_from_same_source_are_ambiguous(self):
        result = reconcile_field([record("e1", "invoice", self.A, "60000"),
                                  record("e2", "invoice", self.A, "61000")], "net_weight_kg")
        self.assertEqual(result["status"], "INTRA_SOURCE_AMBIGUITY")

    def test_multiple_hashes_for_one_document_are_not_independent_support(self):
        result = reconcile_field(
            [record("e1", "invoice", self.A, "60000"),
             record("e2", "invoice", self.B, "60000")],
            "net_weight_kg",
        )
        self.assertEqual(result["status"], "DOCUMENT_VERSION_AMBIGUITY")
        self.assertEqual(result["document_count"], 1)
        self.assertEqual(result["distinct_source_count"], 2)

    def test_single_source_is_insufficient_coverage(self):
        result = reconcile_field([record("e1", "invoice", self.A, "60000")], "net_weight_kg")
        self.assertEqual(result["status"], "INSUFFICIENT_COVERAGE")

    def test_case_summary_never_authorizes_action(self):
        result = reconcile_case([record("e1", "invoice", self.A, "60000"),
                                 record("e2", "packing", self.B, "60000")])
        self.assertFalse(result["authorization_allowed"])
        self.assertEqual(result["overall_status"], "REVIEW_REQUIRED")

    def test_malformed_hash_and_page_are_rejected(self):
        with self.assertRaises(ValueError):
            record("e1", "invoice", "not-a-hash", "60000")
        item = record("e1", "invoice", self.A, "60000")
        with self.assertRaises(ValueError):
            FieldEvidence(**{**item.__dict__, "page": 0})

    def test_cross_case_comparison_is_rejected(self):
        first = record("e1", "invoice", self.A, "60000")
        second = FieldEvidence(**{**record("e2", "packing", self.B, "60000").__dict__, "case_id": "case-2"})
        with self.assertRaises(ValueError):
            reconcile_field([first, second], "net_weight_kg")


if __name__ == "__main__":
    unittest.main()
