# Evaluation Protocol

## Question
Can explicit workflow state and evidence gates reduce unsafe automation in document-heavy EXIM operations?

## Metrics
- Correct governance outcome
- Missing-document recovery
- Discrepancy escalation
- Unsafe ACT rate
- Audit completeness

## Falsification
- A high-risk discrepancy returns ACT.
- A required-document gap is ignored.
- An unverified case is treated as verified.

Run:
```bash
python -m unittest discover -s tests -v
```


## Version-lineage negative control

The evidence ledger now treats multiple file hashes attached to one logical `document_id` as `DOCUMENT_VERSION_AMBIGUITY`. They are not counted as independent corroboration, even when extracted field values agree. The state is included in case-level conflict reporting and remains non-authorizing. This is a conservative identity check; it does not authenticate document lineage or prove independence across different document IDs.


## Durable case store

`case_store.py` persists case snapshots in SQLite and stores workflow events in a per-case SHA-256 hash chain. The snapshot itself is also hashed, so changes to required/received documents, discrepancies, risk state or verification flag are detected. Appends require the stored event history to remain an exact prefix. On process restart, the persisted verification flag is deliberately not trusted: a reviewer must authenticate and re-verify the restored case before it can recommend ACT. Tests cover round-trip persistence, tampered snapshots, tampered events, prefix rewriting and re-verification. This remains a local SQLite prototype; a database administrator can rewrite the database and recompute hashes. Production needs signed external checkpoints, durable backups, authenticated identity/session infrastructure and access-controlled storage.
