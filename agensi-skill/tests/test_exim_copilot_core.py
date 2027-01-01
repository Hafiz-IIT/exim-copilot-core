import unittest


def verified_case(case_id, required_documents):
 return Case(case_id, required_documents, verification_authenticator=lambda reviewer: reviewer == "reviewer")
from exim_copilot_core import Case,CaseValidationError,Recommendation,VerificationError
from role_policy import PermissionDenied,Role,WorkflowService
class CoreTests(unittest.TestCase):
 def test_verification_fails_closed_without_authenticator(self):
  c=Case("x",{"invoice"});c.add_document("invoice")
  with self.assertRaises(PermissionError):c.mark_verified("reviewer")
 def test_untrusted_reviewer_is_rejected(self):
  c=Case("x",{"invoice"},verification_authenticator=lambda reviewer:False);c.add_document("invoice")
  with self.assertRaises(PermissionError):c.mark_verified("reviewer")
 def test_missing_docs_asks(self):
  c=Case("x",{"invoice","packing_list"});c.add_document("invoice");self.assertEqual(c.recommend(),Recommendation.ASK)
 def test_complete_unverified_verify(self):
  c=Case("x",{"invoice"});c.add_document("invoice");self.assertEqual(c.recommend(),Recommendation.VERIFY)
 def test_verified_clean_act(self):
  c=verified_case("x",{"invoice"});c.add_document("invoice");c.mark_verified("reviewer");self.assertEqual(c.recommend(),Recommendation.ACT);self.assertTrue(c.verification_current)
 def test_added_document_invalidates(self):
  c=verified_case("x",{"invoice"});c.add_document("invoice");c.mark_verified("reviewer");c.add_document("packing_list");self.assertFalse(c.verification_current)
 def test_new_discrepancy_invalidates(self):
  c=verified_case("x",{"invoice"});c.add_document("invoice");c.mark_verified("reviewer");c.add_discrepancy("mismatch",evidence_refs=("evidence-1",));self.assertFalse(c.verification_current)
 def test_missing_blocks_verify(self):
  c=verified_case("x",{"invoice","packing_list"});c.add_document("invoice")
  with self.assertRaises(VerificationError):c.mark_verified("reviewer")
 def test_open_discrepancy_blocks_verify(self):
  c=verified_case("x",{"invoice"});c.add_document("invoice");c.add_discrepancy("wrong weight",evidence_refs=("evidence-1",))
  with self.assertRaises(VerificationError):c.mark_verified("reviewer")
 def test_high_severity_escalates(self):
  c=Case("x",{"invoice"});c.add_document("invoice");c.add_discrepancy("weight mismatch",evidence_refs=("evidence-1",),severity="high");self.assertEqual(c.recommend(),Recommendation.ESCALATE)
 def test_unknown_evidence_ref_rejected(self):
  c=Case("x",{"invoice"})
  with self.assertRaises(CaseValidationError):c.add_discrepancy("finding",evidence_refs=("missing",))
 def test_duplicate_evidence_id_rejected(self):
  c=Case("x",{"invoice"});c.add_document("invoice",evidence_id="same")
  with self.assertRaises(CaseValidationError):c.add_document("packing_list",evidence_id="same")
 def test_audit_chain_valid(self):
  c=verified_case("x",{"invoice"});c.add_document("invoice");c.mark_verified("reviewer");self.assertTrue(c.verify_audit_chain())
 def test_packet_has_evidence(self):
  c=Case("x",{"invoice"});c.add_document("invoice",evidence_id="inv-1",source_label="synthetic");p=c.evidence_packet();self.assertEqual(p["evidence"][0]["source_label"],"synthetic")
class RoleTests(unittest.TestCase):
 def test_trader_cannot_verify(self):
  c=Case("x",{"invoice"});s=WorkflowService(c);s.add_document(Role.TRADER,"invoice")
  with self.assertRaises(PermissionDenied):s.mark_verified(Role.TRADER)
 def test_reviewer_can_verify(self):
  c=verified_case("x",{"invoice"});s=WorkflowService(c);s.add_document(Role.TRADER,"invoice");s.mark_verified(Role.REVIEWER);self.assertEqual(c.recommend(),Recommendation.ACT)
 def test_broker_can_record_discrepancy(self):
  c=Case("x",{"invoice"});s=WorkflowService(c);s.add_document(Role.TRADER,"invoice");s.add_discrepancy(Role.BROKER,"mismatch",evidence_refs=("evidence-1",));self.assertEqual(len(c.open_discrepancies),1)
 def test_trader_cannot_resolve(self):
  c=Case("x",{"invoice"});s=WorkflowService(c);s.add_document(Role.TRADER,"invoice");s.add_discrepancy(Role.BROKER,"mismatch",evidence_refs=("evidence-1",))
  with self.assertRaises(PermissionDenied):s.resolve_discrepancy(Role.TRADER,"discrepancy-1",resolution_note="checked")
if __name__=="__main__":unittest.main()
