# EXIM Copilot Core

Governed workflow core for AI-assisted trade document review: evidence → discrepancies → verification → recommendation → authorized next step.

## Implemented prototype
- Required/received document tracking
- Evidence IDs, source labels and optional fingerprints
- Evidence-linked discrepancy records with severity
- Verification tied to a state digest; new evidence/findings invalidate prior verification
- ASK / VERIFY / ESCALATE / ACT recommendations
- Role-checked workflow service example
- Structured evidence packet and hash-linked audit events
- Deterministic unit tests and CI

## Try it
Python 3.10+; no third-party runtime dependencies.

```bash
python -m unittest discover -s tests -v
python exim_copilot_core.py
```

## Example
```python
from exim_copilot_core import Case
case = Case("sample-001", {"invoice", "packing_list"})
case.add_document("invoice", evidence_id="inv-1", source_label="synthetic invoice")
case.add_document("packing_list", evidence_id="pl-1", source_label="synthetic packing list")
print(case.recommend().value)  # VERIFY: no human review yet
case.mark_verified("authorized-reviewer")
print(case.recommend().value)  # ACT: eligible for next authorized step
print(case.verify_audit_chain())  # True
```

## Boundaries
Prototype decision support only—not customs/legal advice, official HS/RITC classification, filing, production EXIM automation, or shipment execution. No ICEGATE/DGFT/customs/OCR/database integrations. Source labels and fingerprints do not prove authenticity. Human review remains necessary.

The role policy is an in-process example, not identity authentication. The hash chain can detect certain edits but is not tamper-proof against an attacker controlling runtime or storage. Use synthetic or redacted samples; do not commit confidential business records.

## Agensi skill package
A draft self-contained skill package is in [agensi-skill/](agensi-skill/). It requires validation and marketplace review before being described as production-ready.

## License
MIT. See LICENSE.
