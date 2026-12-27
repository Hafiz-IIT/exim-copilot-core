from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Callable
from enum import Enum


class Recommendation(str, Enum):
    ACT = "ACT"
    ASK = "ASK"
    VERIFY = "VERIFY"
    ESCALATE = "ESCALATE"


@dataclass
class Case:
    case_id: str
    required_documents: set[str]
    received_documents: set[str] = field(default_factory=set)
    discrepancies: list[str] = field(default_factory=list)
    _verification_complete: bool = field(default=False, init=False, repr=False)
    high_risk: bool = False
    events: list[str] = field(default_factory=list)
    verification_authenticator: Callable[[str], bool] | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.case_id, str) or not self.case_id.strip():
            raise ValueError("case_id must be a non-empty string")
        if not isinstance(self.required_documents, set) or any(
            not isinstance(kind, str) or not kind.strip() for kind in self.required_documents
        ):
            raise ValueError("required_documents must be a set of non-empty strings")
        if not isinstance(self.received_documents, set) or any(
            not isinstance(kind, str) or not kind.strip() for kind in self.received_documents
        ):
            raise ValueError("received_documents must be a set of non-empty strings")
        if not isinstance(self.discrepancies, list) or any(
            not isinstance(item, str) or not item.strip() for item in self.discrepancies
        ):
            raise ValueError("discrepancies must be a list of non-empty strings")
        if not isinstance(self.events, list) or any(not isinstance(item, str) for item in self.events):
            raise ValueError("events must be a list of strings")
        if self.verification_authenticator is not None and not callable(self.verification_authenticator):
            raise ValueError("verification_authenticator must be callable or None")
        # Detach the case from caller-owned containers supplied at construction.
        self.required_documents = set(self.required_documents)
        self.received_documents = set(self.received_documents)
        self.discrepancies = list(self.discrepancies)
        self.events = list(self.events)
        if type(self.high_risk) is not bool:
            raise ValueError("high_risk must be a boolean")

    def add_document(self, kind: str) -> None:
        if not isinstance(kind, str) or not kind.strip():
            raise ValueError("document kind must be a non-empty string")
        self.received_documents.add(kind.strip())
        self._invalidate_verification("document_added")
        self.events.append(f"document:{kind.strip()}")

    def add_discrepancy(self, detail: str) -> None:
        if not isinstance(detail, str) or not detail.strip():
            raise ValueError("discrepancy detail must be a non-empty string")
        self.discrepancies.append(detail.strip())
        self._invalidate_verification("discrepancy_added")
        self.events.append(f"discrepancy:{detail.strip()}")

    def resolve_discrepancy(self, detail: str, *, resolver_id: str) -> None:
        if not isinstance(detail, str) or not detail.strip():
            raise ValueError("discrepancy detail must be a non-empty string")
        if not isinstance(resolver_id, str) or not resolver_id.strip():
            raise ValueError("resolver_id must be a non-empty string")
        if self.verification_authenticator is None:
            raise PermissionError("no trusted verification authenticator is configured")
        authenticated = self.verification_authenticator(resolver_id)
        if type(authenticated) is not bool:
            raise TypeError("verification_authenticator must return a boolean")
        if not authenticated:
            raise PermissionError("reviewer identity was not authenticated")
        normalized = detail.strip()
        try:
            index = self.discrepancies.index(normalized)
        except ValueError as exc:
            raise ValueError("discrepancy is not open on this case") from exc
        self.discrepancies.pop(index)
        self.events.append(f"discrepancy:resolved:{normalized}:by:{resolver_id.strip()}")

    @property
    def verification_complete(self) -> bool:
        return self._verification_complete

    def _invalidate_verification(self, reason: str) -> None:
        if self._verification_complete:
            self._verification_complete = False
            self.events.append(f"verification:invalidated:{reason}")

    def mark_verified(self, *, verifier_id: str) -> None:
        if not isinstance(verifier_id, str) or not verifier_id.strip():
            raise ValueError("verifier_id must be a non-empty string")
        if self.verification_authenticator is None:
            raise PermissionError("no trusted verification authenticator is configured")
        authenticated = self.verification_authenticator(verifier_id)
        if type(authenticated) is not bool:
            raise TypeError("verification_authenticator must return a boolean")
        if not authenticated:
            raise PermissionError("reviewer identity was not authenticated")
        if self.missing_documents:
            raise ValueError("cannot mark case verified while required documents are missing")
        if self.discrepancies:
            raise ValueError("cannot mark case verified while discrepancies remain unresolved")
        self._verification_complete = True
        self.events.append("verification:complete")

    @property
    def missing_documents(self) -> set[str]:
        return self.required_documents - self.received_documents

    def recommend(self) -> Recommendation:
        if self.high_risk and self.discrepancies:
            return Recommendation.ESCALATE
        if self.missing_documents:
            return Recommendation.ASK
        if self.discrepancies or not self.verification_complete:
            return Recommendation.VERIFY
        return Recommendation.ACT

    def evidence_packet(self) -> dict:
        return {
            "case_id": self.case_id,
            "received_documents": sorted(self.received_documents),
            "missing_documents": sorted(self.missing_documents),
            "discrepancies": list(self.discrepancies),
            "verification_complete": self.verification_complete,
            "high_risk": self.high_risk,
            "recommendation": self.recommend().value,
            "events": list(self.events),
        }


if __name__ == "__main__":
    case = Case("demo", {"invoice", "packing_list", "declaration"})
    case.add_document("invoice")
    case.add_document("packing_list")
    print(case.evidence_packet())
