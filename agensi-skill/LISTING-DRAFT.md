# Agensi Marketplace Listing Draft

## Name
Evidence-Gated Trade Document Review

## Short description
An agent skill for structured review of user-provided trade-document data: track missing documents, surface cross-document inconsistencies, link findings to evidence, and recommend ASK / VERIFY / ESCALATE / ACT without silently crossing authorization boundaries.

## What it helps with
- Organizing document review across invoices, packing lists, and user-defined shipment records
- Tracking source IDs and evidence references
- Separating missing information from mismatches and unresolved risk
- Producing a structured review report with uncertainty and next steps
- Applying a small deterministic local workflow core for case state, evidence records, verification invalidation, and audit-event checks

## What it does not do
- OCR or extract data from PDFs/images by itself
- Connect to ICEGATE, DGFT, customs, banks, carriers, or business systems
- Provide official HS/RITC classification or customs/legal advice
- File declarations, approve payments, release shipments, or execute external actions
- Authenticate document sources or reviewer identities

## Requirements
Python 3.10+ for optional local core use. No third-party runtime dependencies in the included prototype.

## Suggested initial price
Free launch for demand validation. Consider a paid enhanced edition only after measuring actual views, installs, repeat use, and user requests. Any future price is an experiment, not a forecast of sales.

## Status
Prototype / early access. Human review required. Synthetic examples included; production or regulatory suitability is not claimed.
