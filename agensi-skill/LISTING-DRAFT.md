# Agensi Marketplace Listing Draft

## Name
Evidence-Gated Trade Document Review

## Short description
A self-contained local agent skill for evidence-linked trade-document review. Compares user-supplied extracted fields, validates evidence references and discrepancy state, and returns ASK, VERIFY, or ESCALATE through a deterministic Python CLI. A host integration can enable ACT only with a trusted reviewer authenticator.

## What it helps with
- Comparing values already extracted from user-provided invoices, packing lists, shipment records, and declarations.
- Organizing a review around a user-configured document checklist.
- Tracking stable evidence IDs and source labels.
- Recording discrepancies, severity, and source references.
- Preventing stale verification after case-state changes.
- Producing a machine-readable evidence packet and hash-linked event sequence.
- Running a documented JSON CLI with no third-party runtime dependencies.

## Intended users
Trade-document reviewers, freight/export-import operations analysts, and agent builders prototyping evidence-gated workflows.

## Inputs and outputs
The buyer's agent reads documents available in its local environment or accepts user-provided text/extracted fields, performs semantic comparisons, then passes structured JSON to the bundled CLI. The CLI returns a structured packet containing received and missing document types, evidence references, discrepancies, verification state, recommendation, and audit events.

Example: `python exim_copilot_cli.py --input case.json --output review-result.json`.

## Requirements
Python 3.10+; standard library only. No API key, pip dependency, or remote service is required for core functionality. Input JSON is limited to 1 MB.

## Limitations
The package does not include OCR/PDF extraction, live ICEGATE/DGFT/customs/carrier/bank integrations, official HS/RITC classification, regulatory lookup, source authenticity verification, authenticated identities, durable database storage, or an externally anchored audit service. It validates structured findings supplied by the agent; it cannot establish that the underlying documents or extracted values are true. The bundled CLI has no identity provider and cannot authenticate reviewers or mark cases verified. A host integration must inject a trusted reviewer authenticator before the core can return ACT. Role checks are illustrative. The hash chain is not a secure external audit log. ACT means only that the local workflow considers the case eligible for a subsequent separately authorized step; it does not authorize external action.

This is prototype decision support, not legal, customs, tax, financial, or compliance advice.

## Privacy
Use synthetic or redacted data. Do not submit credentials, personal data, customer-confidential records, bank details, or unredacted shipment documents.

## Suggested launch approach
Free launch for demand validation. Revisit pricing only after actual views, installs, repeat use, and user feedback are available. No demand, sales, or earnings are represented or guaranteed.
