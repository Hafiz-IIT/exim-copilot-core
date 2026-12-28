from __future__ import annotations

"""JSON command-line interface for the local evidence-gated review engine."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from exim_copilot_core import Case, CaseValidationError, VerificationError

MAX_INPUT_BYTES = 1_000_000
TOP_LEVEL_KEYS = {"case_id", "required_documents", "high_risk", "evidence", "discrepancies", "reviewer_attestation"}
EVIDENCE_KEYS = {"evidence_id", "document_type", "source_label", "content_fingerprint"}
DISCREPANCY_KEYS = {"discrepancy_id", "detail", "evidence_refs", "severity", "resolution"}
ATTESTATION_KEYS = {"reviewer", "confirm_reviewed_current_evidence"}


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant is not allowed: {value}")


def _object(value: Any, name: str, allowed: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    unknown = set(value) - allowed
    if unknown:
        raise ValueError(f"unknown field(s) in {name}: {sorted(unknown)}")
    return value


def _string_list(value: Any, name: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValueError(f"{name} must be an array of strings")
    return value


def build_packet(data: Any) -> dict[str, Any]:
    obj = _object(data, "input", TOP_LEVEL_KEYS)
    required = _string_list(obj.get("required_documents"), "required_documents")
    evidence_rows = obj.get("evidence", [])
    discrepancy_rows = obj.get("discrepancies", [])
    if not isinstance(evidence_rows, list):
        raise ValueError("evidence must be an array")
    if not isinstance(discrepancy_rows, list):
        raise ValueError("discrepancies must be an array")
    high_risk = obj.get("high_risk", False)
    if not isinstance(high_risk, bool):
        raise ValueError("high_risk must be a boolean")

    case = Case(obj.get("case_id"), set(required), high_risk=high_risk)
    for index, raw in enumerate(evidence_rows):
        row = _object(raw, f"evidence[{index}]", EVIDENCE_KEYS)
        case.add_document(
            row.get("document_type"),
            evidence_id=row.get("evidence_id"),
            source_label=row.get("source_label"),
            content_fingerprint=row.get("content_fingerprint"),
            actor="agent_input",
        )

    for index, raw in enumerate(discrepancy_rows):
        row = _object(raw, f"discrepancies[{index}]", DISCREPANCY_KEYS)
        refs = _string_list(row.get("evidence_refs", []), f"discrepancies[{index}].evidence_refs")
        case.add_discrepancy(
            row.get("detail"),
            discrepancy_id=row.get("discrepancy_id"),
            evidence_refs=tuple(refs),
            severity=row.get("severity", "medium"),
            actor="agent_analysis",
        )
        resolution = row.get("resolution")
        if resolution is not None:
            resolution_obj = _object(resolution, f"discrepancies[{index}].resolution", {"reviewer", "note"})
            reviewer = resolution_obj.get("reviewer")
            if not isinstance(reviewer, str) or not reviewer.strip():
                raise ValueError(f"discrepancies[{index}].resolution.reviewer must be a non-empty string")
            case.resolve_discrepancy(
                case.discrepancies.keys().__iter__().__next__() if False else row.get("discrepancy_id", f"discrepancy-{index + 1}"),
                resolution_note=resolution_obj.get("note"),
                actor=reviewer,
            )

    attestation = obj.get("reviewer_attestation")
    if attestation is not None:
        attestation = _object(attestation, "reviewer_attestation", ATTESTATION_KEYS)
        reviewer = attestation.get("reviewer")
        confirmed = attestation.get("confirm_reviewed_current_evidence")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("reviewer_attestation.reviewer must be a non-empty string")
        if confirmed is not True:
            raise ValueError("reviewer attestation requires confirm_reviewed_current_evidence: true")
        case.mark_verified(reviewer)

    packet = case.evidence_packet()
    packet["schema_version"] = "1.0"
    packet["engine"] = "exim-copilot-core"
    packet["limitations"] = [
        "Source labels and fingerprints do not establish document authenticity.",
        "The engine validates supplied records; it does not extract or independently verify document contents.",
        "Reviewer names are assertions supplied by the caller, not authenticated identities.",
        "ACT means eligible for the next separately authorized step; it does not execute or authorize external actions.",
    ]
    return packet


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a local evidence-gated EXIM document review from JSON.")
    parser.add_argument("--input", default="-", help="JSON input file; use - for stdin (default)")
    parser.add_argument("--output", default="-", help="JSON output file; use - for stdout (default)")
    args = parser.parse_args(argv)

    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        else:
            raw = Path(args.input).read_bytes()
        if len(raw) > MAX_INPUT_BYTES:
            raise ValueError(f"input exceeds {MAX_INPUT_BYTES} bytes")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys, parse_constant=_reject_constant)
        packet = build_packet(data)
        rendered = json.dumps(packet, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        if args.output == "-":
            sys.stdout.write(rendered)
        else:
            Path(args.output).write_text(rendered, encoding="utf-8")
        return 0
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, CaseValidationError, VerificationError) as exc:
        print(f"exim-copilot: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
