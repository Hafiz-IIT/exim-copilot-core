from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

from exim_copilot_core import Case


class Role(str, Enum):
    TRADER = "trader"
    BROKER = "broker"
    FREIGHT_FORWARDER = "freight_forwarder"
    LOGISTICS_OPERATOR = "logistics_operator"
    REVIEWER = "reviewer"


PERMISSIONS = {
    Role.TRADER: {"upload_document"},
    Role.BROKER: {"upload_document", "record_discrepancy"},
    Role.FREIGHT_FORWARDER: {"upload_document"},
    Role.LOGISTICS_OPERATOR: {"upload_document"},
    Role.REVIEWER: {"upload_document", "record_discrepancy", "resolve_discrepancy", "mark_verified"},
}


class PermissionDenied(RuntimeError):
    pass


@dataclass(frozen=True)
class RolePolicy:
    def can(self, role: Role, permission: str) -> bool:
        return isinstance(role, Role) and permission in PERMISSIONS.get(role, set())

    def require(self, role: Role, permission: str) -> None:
        if not self.can(role, permission):
            role_name = role.value if isinstance(role, Role) else "unknown"
            raise PermissionDenied(f"{role_name} lacks permission: {permission}")


class WorkflowService:
    """Role-gated workflow adapter.

    The host application must inject a resolver backed by its authenticated
    identity/session layer. A caller-supplied role string is never trusted.
    """

    def __init__(
        self,
        case: Case,
        principal_role_resolver: Callable[[str], Role | None] | None = None,
        policy: RolePolicy | None = None,
    ):
        self.case = case
        self.principal_role_resolver = principal_role_resolver
        self.policy = policy or RolePolicy()

    def _require_principal(self, principal_id: str, permission: str) -> Role:
        if not isinstance(principal_id, str) or not principal_id.strip():
            raise PermissionDenied("authenticated principal is required")
        if self.principal_role_resolver is None:
            raise PermissionDenied("no trusted principal-role resolver is configured")
        role = self.principal_role_resolver(principal_id)
        if not isinstance(role, Role):
            raise PermissionDenied("principal identity or role was not authenticated")
        self.policy.require(role, permission)
        return role

    def add_document(self, principal_id: str, kind: str) -> None:
        role = self._require_principal(principal_id, "upload_document")
        self.case.add_document(kind)
        self.case.events.append(f"actor:{principal_id}:{role.value}:upload_document")

    def add_discrepancy(self, principal_id: str, detail: str) -> None:
        role = self._require_principal(principal_id, "record_discrepancy")
        self.case.add_discrepancy(detail)
        self.case.events.append(f"actor:{principal_id}:{role.value}:record_discrepancy")

    def resolve_discrepancy(self, principal_id: str, detail: str) -> None:
        role = self._require_principal(principal_id, "resolve_discrepancy")
        self.case.resolve_discrepancy(detail, resolver_id=principal_id)
        self.case.events.append(f"actor:{principal_id}:{role.value}:resolve_discrepancy")

    def mark_verified(self, principal_id: str) -> None:
        role = self._require_principal(principal_id, "mark_verified")
        self.case.mark_verified(verifier_id=principal_id)
        self.case.events.append(f"actor:{principal_id}:{role.value}:mark_verified")
