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
