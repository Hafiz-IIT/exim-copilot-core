from __future__ import annotations
"""In-process role policy example; not an authentication system."""
from dataclasses import dataclass
from enum import Enum
from exim_copilot_core import Case
class Role(str,Enum):
    TRADER="trader"; BROKER="broker"; FREIGHT_FORWARDER="freight_forwarder"; LOGISTICS_OPERATOR="logistics_operator"; REVIEWER="reviewer"
PERMISSIONS={Role.TRADER:{"upload_document"},Role.BROKER:{"upload_document","record_discrepancy"},Role.FREIGHT_FORWARDER:{"upload_document"},Role.LOGISTICS_OPERATOR:{"upload_document"},Role.REVIEWER:{"upload_document","record_discrepancy","mark_verified","resolve_discrepancy"}}
class PermissionDenied(RuntimeError): pass
@dataclass(frozen=True)
class RolePolicy:
    def can(self,role,permission): return isinstance(role,Role) and permission in PERMISSIONS.get(role,set())
    def require(self,role,permission):
        if not self.can(role,permission): raise PermissionDenied(f"{role.value if isinstance(role,Role) else 'unknown'} lacks permission: {permission}")
class WorkflowService:
    def __init__(self,case:Case,policy:RolePolicy|None=None): self.case,self.policy=case,policy or RolePolicy()
    def add_document(self,role:Role,kind,**metadata):
        self.policy.require(role,"upload_document"); self.case.add_document(kind,actor=role.value,**metadata)
    def add_discrepancy(self,role:Role,detail,**metadata):
        self.policy.require(role,"record_discrepancy"); self.case.add_discrepancy(detail,actor=role.value,**metadata)
    def resolve_discrepancy(self,role:Role,discrepancy_id,*,resolution_note):
        self.policy.require(role,"resolve_discrepancy"); self.case.resolve_discrepancy(discrepancy_id,resolution_note=resolution_note,actor=role.value)
    def mark_verified(self,role:Role):
        self.policy.require(role,"mark_verified"); self.case.mark_verified(role.value)
