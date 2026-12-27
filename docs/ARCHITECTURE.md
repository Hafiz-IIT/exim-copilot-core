# Architecture

## Flow
Case intake → required-document tracking → discrepancy registry → authenticated discrepancy resolution → independent verification → risk gate → ACT / ASK / VERIFY / ESCALATE → evidence packet.

## Invariants
1. Missing required documents must trigger ASK.
2. Unverified complete cases must not ACT.
3. High-risk open discrepancies must escalate.
4. Discrepancy resolution requires an authenticated reviewer and is appended to the case event history.
5. Resolving a discrepancy does not itself verify the case; a separate authenticated verification step is required.
6. New documents or discrepancies invalidate any previous verification.

## Trust boundary
The host must inject a principal-role resolver backed by an authenticated identity/session layer and a verification authenticator backed by an independent reviewer identity source. A role string supplied by an untrusted caller is not an identity proof.

## Persistence
The SQLite case store records snapshots and a per-case hash-chained event history. This detects ordinary tampering but is not tamper-proof against an actor who can rewrite the database and recompute hashes. Production requires externally anchored signed checkpoints, authenticated authorization, backup controls and operational monitoring.

## Boundary
Adapters for OCR, government systems, sensors, databases or LLMs must preserve provenance and explicit failure states. This repository does not itself provide OCR, government API access, customs-law decisions or production deployment.
