from __future__ import annotations
"""Evidence-gated EXIM review prototype; not a filing or execution system."""
from dataclasses import asdict, dataclass, field
from enum import Enum
import hashlib, json
from typing import Any
from collections.abc import Callable

class Recommendation(str, Enum):
    ACT="ACT"; ASK="ASK"; VERIFY="VERIFY"; ESCALATE="ESCALATE"
class CaseValidationError(ValueError): pass
class VerificationError(RuntimeError): pass

def _clean(value: str, name: str, limit: int=500) -> str:
    if not isinstance(value,str): raise CaseValidationError(f"{name} must be a string")
    value=value.strip()
    if not value or len(value)>limit: raise CaseValidationError(f"{name} must contain 1..{limit} characters")
    return value

@dataclass(frozen=True)
class Evidence:
    evidence_id:str; document_type:str; source_label:str; content_fingerprint:str|None=None
    def __post_init__(self):
        object.__setattr__(self,"evidence_id",_clean(self.evidence_id,"evidence_id",100))
        object.__setattr__(self,"document_type",_clean(self.document_type,"document_type",100).lower())
        object.__setattr__(self,"source_label",_clean(self.source_label,"source_label",250))
        if self.content_fingerprint is not None: object.__setattr__(self,"content_fingerprint",_clean(self.content_fingerprint,"fingerprint",128))

@dataclass(frozen=True)
class Discrepancy:
    discrepancy_id:str; detail:str; evidence_refs:tuple[str,...]=(); severity:str="medium"; resolved:bool=False
    def __post_init__(self):
        object.__setattr__(self,"discrepancy_id",_clean(self.discrepancy_id,"discrepancy_id",100))
        object.__setattr__(self,"detail",_clean(self.detail,"detail",1000))
        severity=_clean(self.severity,"severity",20).lower()
        if severity not in {"low","medium","high","critical"}: raise CaseValidationError("severity must be low, medium, high, or critical")
        object.__setattr__(self,"severity",severity)
        object.__setattr__(self,"evidence_refs",tuple(_clean(x,"evidence_ref",100) for x in self.evidence_refs))

@dataclass(frozen=True)
class AuditEvent:
    sequence:int; actor:str; action:str; payload:dict[str,Any]; previous_hash:str; event_hash:str

@dataclass
class Case:
    case_id:str; required_documents:set[str]; high_risk:bool=False
    evidence:dict[str,Evidence]=field(default_factory=dict)
    discrepancies:dict[str,Discrepancy]=field(default_factory=dict)
    verification_snapshot:str|None=None; verified_by:str|None=None
    events:list[AuditEvent]=field(default_factory=list)
    verification_authenticator:Callable[[str],bool]|None=field(default=None,repr=False,compare=False)
    def __post_init__(self):
        self.case_id=_clean(self.case_id,"case_id",100)
        self.required_documents={_clean(x,"required_document",100).lower() for x in self.required_documents}
        if type(self.high_risk) is not bool: raise CaseValidationError("high_risk must be boolean")
        if self.verification_authenticator is not None and not callable(self.verification_authenticator):
            raise CaseValidationError("verification_authenticator must be callable or None")
        self.required_documents=set(self.required_documents)
        self._record("system","case_created",{"required_documents":sorted(self.required_documents),"high_risk":self.high_risk})
    def _record(self,actor,action,payload):
        actor,action=_clean(actor,"actor",100),_clean(action,"action",100)
        previous=self.events[-1].event_hash if self.events else "0"*64
        body={"sequence":len(self.events)+1,"actor":actor,"action":action,"payload":payload,"previous_hash":previous}
        encoded=json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=False)
        self.events.append(AuditEvent(**body,event_hash=hashlib.sha256(encoded.encode()).hexdigest()))
    def add_document(self,kind,*,evidence_id=None,source_label=None,content_fingerprint=None,actor="system"):
        kind=_clean(kind,"document_type",100).lower()
        item=Evidence(evidence_id or f"evidence-{len(self.evidence)+1}",kind,source_label or kind,content_fingerprint)
        if item.evidence_id in self.evidence: raise CaseValidationError(f"duplicate evidence_id: {item.evidence_id}")
        self.evidence[item.evidence_id]=item; self.verification_snapshot=self.verified_by=None
        self._record(actor,"document_added",asdict(item)); return item
    def add_discrepancy(self,detail,*,discrepancy_id=None,evidence_refs=(),severity="medium",actor="system"):
        item=Discrepancy(discrepancy_id or f"discrepancy-{len(self.discrepancies)+1}",detail,evidence_refs,severity)
        if item.discrepancy_id in self.discrepancies: raise CaseValidationError(f"duplicate discrepancy_id: {item.discrepancy_id}")
        unknown=set(item.evidence_refs)-set(self.evidence)
        if unknown: raise CaseValidationError(f"unknown evidence references: {sorted(unknown)}")
        self.discrepancies[item.discrepancy_id]=item; self.verification_snapshot=self.verified_by=None
        self._record(actor,"discrepancy_added",asdict(item)); return item
    def resolve_discrepancy(self,discrepancy_id,*,resolution_note,actor="system"):
        if discrepancy_id not in self.discrepancies: raise CaseValidationError(f"unknown discrepancy_id: {discrepancy_id}")
        note=_clean(resolution_note,"resolution_note",1000); old=self.discrepancies[discrepancy_id]
        self.discrepancies[discrepancy_id]=Discrepancy(old.discrepancy_id,old.detail+" | Resolution: "+note,old.evidence_refs,old.severity,True)
        self.verification_snapshot=self.verified_by=None; self._record(actor,"discrepancy_resolved",{"id":discrepancy_id,"note":note})
    @property
    def received_documents(self): return {e.document_type for e in self.evidence.values()}
    @property
    def missing_documents(self): return self.required_documents-self.received_documents
    @property
    def open_discrepancies(self): return [d for d in self.discrepancies.values() if not d.resolved]
    def _state_digest(self):
        state={"case_id":self.case_id,"required_documents":sorted(self.required_documents),"evidence":[asdict(e) for e in sorted(self.evidence.values(),key=lambda x:x.evidence_id)],"discrepancies":[asdict(d) for d in sorted(self.discrepancies.values(),key=lambda x:x.discrepancy_id)],"high_risk":self.high_risk}
        return hashlib.sha256(json.dumps(state,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    @property
    def verification_current(self): return self.verification_snapshot is not None and self.verification_snapshot==self._state_digest()
    def mark_verified(self,reviewer):
        reviewer=_clean(reviewer,"reviewer",100)
        if self.verification_authenticator is None:
            raise PermissionError("no trusted verification authenticator is configured")
        authenticated=self.verification_authenticator(reviewer)
        if type(authenticated) is not bool:
            raise TypeError("verification_authenticator must return a boolean")
        if not authenticated:
            raise PermissionError("reviewer identity was not authenticated")
        if self.missing_documents: raise VerificationError(f"missing documents: {sorted(self.missing_documents)}")
        if self.open_discrepancies: raise VerificationError("open discrepancies remain")
        self.verification_snapshot,self.verified_by=self._state_digest(),reviewer
        self._record(reviewer,"verification_completed",{"state_digest":self.verification_snapshot})
    def recommend(self):
        if self.high_risk and self.open_discrepancies: return Recommendation.ESCALATE
        if any(d.severity in {"high","critical"} for d in self.open_discrepancies): return Recommendation.ESCALATE
        if self.missing_documents: return Recommendation.ASK
        if self.open_discrepancies or not self.verification_current: return Recommendation.VERIFY
        return Recommendation.ACT
    def evidence_packet(self):
        return {"case_id":self.case_id,"received_documents":sorted(self.received_documents),"evidence":[asdict(e) for e in sorted(self.evidence.values(),key=lambda x:x.evidence_id)],"missing_documents":sorted(self.missing_documents),"discrepancies":[asdict(d) for d in sorted(self.discrepancies.values(),key=lambda x:x.discrepancy_id)],"verification_current":self.verification_current,"verified_by":self.verified_by if self.verification_current else None,"high_risk":self.high_risk,"recommendation":self.recommend().value,"audit_events":[asdict(e) for e in self.events]}
    def verify_audit_chain(self):
        previous="0"*64
        for event in self.events:
            body={"sequence":event.sequence,"actor":event.actor,"action":event.action,"payload":event.payload,"previous_hash":previous}
            encoded=json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=False)
            if event.previous_hash!=previous or event.event_hash!=hashlib.sha256(encoded.encode()).hexdigest(): return False
            previous=event.event_hash
        return True
if __name__=="__main__":
    case=Case("demo",{"invoice","packing_list","declaration"})
    case.add_document("invoice",source_label="synthetic invoice")
    case.add_document("packing_list",source_label="synthetic packing list")
    print(json.dumps(case.evidence_packet(),indent=2))
