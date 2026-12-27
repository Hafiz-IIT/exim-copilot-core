"""Field-level evidence ledger and conservative cross-document reconciliation.

Agreement is not proof of correctness or source independence. Identical source
hashes are deduplicated, and extraction confidence is recorded but never treated
as a calibrated probability or authorization signal.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import math
import re
from typing import Any


@dataclass(frozen=True)
class FieldEvidence:
    evidence_id: str
    case_id: str
    document_id: str
    document_type: str
    field_name: str
    value: str
    source_sha256: str
    page: int
    evidence_span: str
    extractor: str
    extraction_confidence: float | None = None

    def __post_init__(self) -> None:
        for name in ("evidence_id", "case_id", "document_id", "document_type",
                     "field_name", "value", "source_sha256", "evidence_span", "extractor"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not re.fullmatch(r"[0-9a-f]{64}", self.source_sha256):
            raise ValueError("source_sha256 must be a lowercase SHA-256 hex digest")
        if isinstance(self.page, bool) or not isinstance(self.page, int) or self.page < 1:
            raise ValueError("page must be a positive 1-based integer")
        confidence = self.extraction_confidence
        if confidence is not None:
            if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
                raise ValueError("extraction_confidence must be numeric or None")
            if not math.isfinite(float(confidence)) or not 0.0 <= float(confidence) <= 1.0:
                raise ValueError("extraction_confidence must be finite and between 0 and 1")


def _normalized(field_name: str, value: str) -> str:
    value = " ".join(value.strip().split())
    if field_name.endswith(("_kg", "_usd", "_amount")):
        try:
            return format(Decimal(value.replace(",", "" )).normalize(), "f")
        except InvalidOperation:
            return value.casefold()
    return value.casefold()


def reconcile_field(records: list[FieldEvidence], field_name: str) -> dict[str, Any]:
    if not isinstance(records, list) or any(not isinstance(item, FieldEvidence) for item in records):
        raise ValueError("records must be a list of FieldEvidence")
    if not isinstance(field_name, str) or not field_name.strip():
        raise ValueError("field_name must be non-empty")
    selected = [item for item in records if item.field_name == field_name]
    if not selected:
        return {"field_name": field_name, "status": "MISSING", "document_count": 0,
                "distinct_source_count": 0, "distinct_values": [], "observations": []}
    case_ids = {item.case_id for item in selected}
    if len(case_ids) != 1:
        raise ValueError("cannot reconcile evidence from multiple cases")
    by_source: dict[str, set[str]] = {}
    hashes_by_document: dict[str, set[str]] = {}
    for item in selected:
        by_source.setdefault(item.source_sha256, set()).add(_normalized(field_name, item.value))
        hashes_by_document.setdefault(item.document_id, set()).add(item.source_sha256)
    values = sorted({value for group in by_source.values() for value in group})
    unique_sources = len(by_source)
    unique_documents = len(hashes_by_document)
    document_version_ambiguity = any(len(hashes) > 1 for hashes in hashes_by_document.values())
    if document_version_ambiguity:
        status = "DOCUMENT_VERSION_AMBIGUITY"
    elif any(len(group) > 1 for group in by_source.values()):
        status = "INTRA_SOURCE_AMBIGUITY"
    elif len(values) > 1 and unique_sources > 1:
        status = "CONFLICT"
    elif unique_sources < 2:
        status = "INSUFFICIENT_COVERAGE" if unique_documents < 2 else "DUPLICATE_SOURCE"
    else:
        status = "AGREES"
    return {
        "field_name": field_name,
        "status": status,
        "document_count": unique_documents,
        "distinct_source_count": unique_sources,
        "distinct_values": values,
        "observations": [
            {
                "document_id": item.document_id,
                "document_type": item.document_type,
                "value": item.value,
                "source_sha256": item.source_sha256,
                "page": item.page,
                "evidence_span": item.evidence_span,
                "extractor": item.extractor,
                "extraction_confidence": item.extraction_confidence,
            }
            for item in selected
        ],
        "interpretation": "Agreement is not proof of truth or independent provenance.",
    }


def reconcile_case(records: list[FieldEvidence]) -> dict[str, Any]:
    if not isinstance(records, list) or any(not isinstance(item, FieldEvidence) for item in records):
        raise ValueError("records must be a list of FieldEvidence")
    case_ids = {item.case_id for item in records}
    if len(case_ids) > 1:
        raise ValueError("records must belong to one case")
    fields = sorted({item.field_name for item in records})
    comparisons = {name: reconcile_field(records, name) for name in fields}
    conflict_states = {"CONFLICT", "INTRA_SOURCE_AMBIGUITY", "DOCUMENT_VERSION_AMBIGUITY"}
    status = "CONFLICTS_PRESENT" if any(
        item["status"] in conflict_states for item in comparisons.values()
    ) else "REVIEW_REQUIRED"
    return {
        "case_id": next(iter(case_ids), None),
        "field_comparisons": comparisons,
        "overall_status": status,
        "authorization_allowed": False,
        "limitations": [
            "This ledger does not authenticate who created or reviewed a document.",
            "Distinct file hashes do not establish independent origins.",
            "Multiple hashes under one document ID are treated as version ambiguity, not independent support.",
            "Agreement does not establish that source documents are truthful.",
            "No extraction confidence value is treated as calibrated.",
        ],
    }
