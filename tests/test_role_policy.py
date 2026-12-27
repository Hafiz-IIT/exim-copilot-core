import unittest

from exim_copilot_core import Case, Recommendation
from role_policy import PermissionDenied, Role, WorkflowService


class RolePolicyTests(unittest.TestCase):
    def setUp(self):
        self.roles = {
            "trader-1": Role.TRADER,
            "broker-1": Role.BROKER,
            "reviewer-1": Role.REVIEWER,
        }

    def service(self, case):
        return WorkflowService(
            case,
            principal_role_resolver=lambda principal_id: self.roles.get(principal_id),
        )

    def test_trader_can_upload_but_cannot_verify(self):
        case = Case("x", {"invoice"}, verification_authenticator=lambda principal: principal == "reviewer-1")
        service = self.service(case)
        service.add_document("trader-1", "invoice")
        with self.assertRaises(PermissionDenied):
            service.mark_verified("trader-1")

    def test_reviewer_can_verify(self):
        case = Case("x", {"invoice"}, verification_authenticator=lambda principal: principal == "reviewer-1")
        service = self.service(case)
        service.add_document("trader-1", "invoice")
        service.mark_verified("reviewer-1")
        self.assertEqual(case.recommend(), Recommendation.ACT)

    def test_reviewer_cannot_bypass_incomplete_case_gate(self):
        case = Case("x", {"invoice", "packing_list"}, verification_authenticator=lambda principal: principal == "reviewer-1")
        service = self.service(case)
        service.add_document("trader-1", "invoice")
        with self.assertRaisesRegex(ValueError, "documents are missing"):
            service.mark_verified("reviewer-1")

    def test_broker_can_record_discrepancy(self):
        case = Case("x", {"invoice"})
        service = self.service(case)
        service.add_discrepancy("broker-1", "weight mismatch")
        self.assertIn("weight mismatch", case.discrepancies)

    def test_only_reviewer_can_resolve_discrepancies(self):
        case = Case("x", {"invoice"}, verification_authenticator=lambda principal: principal == "reviewer-1")
        service = self.service(case)
        service.add_discrepancy("broker-1", "weight mismatch")
        with self.assertRaises(PermissionDenied):
            service.resolve_discrepancy("broker-1", "weight mismatch")
        service.resolve_discrepancy("reviewer-1", "weight mismatch")
        self.assertEqual(case.discrepancies, [])
        self.assertIn("actor:reviewer-1:reviewer:resolve_discrepancy", case.events)

    def test_caller_cannot_supply_role_without_authenticated_resolver(self):
        case = Case("x", {"invoice"})
        service = WorkflowService(case)
        with self.assertRaisesRegex(PermissionDenied, "no trusted principal-role resolver"):
            service.add_document("reviewer", "invoice")

    def test_unknown_principal_is_denied(self):
        case = Case("x", {"invoice"})
        service = self.service(case)
        with self.assertRaisesRegex(PermissionDenied, "not authenticated"):
            service.add_document("unknown", "invoice")


if __name__ == "__main__":
    unittest.main()
