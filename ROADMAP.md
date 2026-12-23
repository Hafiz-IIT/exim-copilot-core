# Roadmap

## Original product ambition

The intended direction is a governed EXIM AI co-pilot for CHA/CNF operators, exporters, importers and logistics stakeholders—not merely a document checklist. The target workflow is to connect trade documents, shipment state, operational evidence and human-authorized actions while retaining provenance and review controls.

The intended capability map includes:

1. **Document intake and extraction:** OCR and structured extraction for commercial invoices, packing lists, Bills of Entry, Shipping Bills and related shipment/customs records.
2. **Trade classification assistance:** HS/RITC suggestions, supporting evidence, confidence/uncertainty, and reviewer confirmation rather than unreviewed legal determinations.
3. **Regulatory workflow connectivity:** eventual, permissioned integrations with relevant DGFT/ICEGATE workflows, subject to access, policy and legal constraints.
4. **Shipment and cargo consistency:** compare declarations against shipment identifiers, container/truck details, weights, item-level observations and future scanner/RFID evidence.
5. **Finance and transaction context:** LC, duty, payment and shipment-finance workflow support, with explicit separation between calculation assistance and authorized financial decisions.
6. **Multi-stakeholder workspace:** role-specific views for CHA/CNF operators, exporters, importers, transporters and reviewers.
7. **Evidence-gated autonomy:** document provenance, cross-source discrepancy detection, action permissions, audit history, verification, escalation and human approval.

## Engineering sequence

1. Add pluggable validators and evidence schemas.
2. Expand stakeholder roles and permission boundaries.
3. Add HS/RITC assistance interfaces with source citations and reviewer sign-off.
4. Add event-driven workflow transitions and durable case history.
5. Connect OCR/extraction behind replaceable interfaces; evaluate field-level precision/recall and document-level failure modes.
6. Add shipment, cargo-observation and sensor evidence adapters.
7. Design permissioned external integration adapters; do not assume API access.
8. Add finance/LC/duty support only with independently tested calculations and explicit human authorization.
9. Evaluate the complete workflow on synthetic and lawfully de-identified cases, including mismatch, missing evidence, stale data, compromised-source and escalation scenarios.

## Current implementation boundary

The current repository is the governance/core layer: case state, required-document tracking, discrepancy recording, reviewer verification state, role policy, recommendation states and an evidence packet. The wider capabilities above are preserved as the intended product direction, not represented as already implemented.
