# Agensi Marketplace Listing Draft

## Name
Evidence-Gated Trade Document Review

## Short description
A local, evidence-first review workflow for user-provided trade-document data. Tracks missing documents, links findings to source evidence, invalidates stale verification, and recommends ASK, VERIFY, ESCALATE, or an authorized next step.

## What it helps with
- Organizing review around a configurable document checklist.
- Tracking evidence IDs, source labels, and optional fingerprints.
- Recording discrepancies with severity and source references.
- Preventing a prior verification from remaining valid after case evidence changes.
- Producing a structured evidence packet and hash-linked event sequence.
- Providing deterministic local tests and a self-contained Python core.

## Intended users
Trade-document reviewers, freight/export-import operations analysts, and agent builders prototyping evidence-gated workflows.

## Inputs and outputs
Inputs are user-provided extracted fields, text, or summaries. Outputs are a structured review summary with missing items, observed discrepancies, evidence references, unresolved risks, assumptions, and a recommended next step. The skill does not perform OCR or retrieve documents from external systems.

## Requirements
Python 3.10+ for the optional deterministic local core. No third-party runtime dependencies.

## Limitations
Prototype decision support only. It does not provide customs or legal advice, official HS/RITC classification, regulatory compliance determinations, OCR, ICEGATE/DGFT/customs integrations, filing, payments, booking, clearance, or shipment execution. Role checks are illustrative and are not authentication. The audit hash chain is not a secure external audit log. ACT means only that the local workflow considers the case eligible for a subsequent authorized step; it does not authorize external action.

## Privacy
Use synthetic or redacted data. Do not submit credentials, personal data, customer-confidential records, bank details, or unredacted shipment documents.

## Suggested launch approach
Free launch for demand validation. Revisit pricing only after actual views, installs, repeat use, and user feedback are available. No demand, sales, or earnings are represented or guaranteed.
