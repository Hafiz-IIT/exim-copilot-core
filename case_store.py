"""SQLite persistence and tamper-evident event history for EXIM cases."""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import sqlite3
import time
from pathlib import Path
from typing import Callable

from exim_copilot_core import Case


class CaseStore:
    """Persist case snapshots and append-only, hash-chained event rows.

    A local SQLite hash chain detects accidental or unsophisticated mutation.
    It is not tamper-proof against an actor who can rewrite the database and
    recompute every digest; production needs an external signed checkpoint.
    """

    def __init__(self, database: str | Path):
        self.db = sqlite3.connect(str(database))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                required_documents TEXT NOT NULL,
                received_documents TEXT NOT NULL,
                discrepancies TEXT NOT NULL,
                high_risk INTEGER NOT NULL CHECK (high_risk IN (0, 1)),
                verification_complete INTEGER NOT NULL CHECK (verification_complete IN (0, 1)),
                updated_at REAL NOT NULL,
                snapshot_sha256 TEXT
            );
            CREATE TABLE IF NOT EXISTS case_events (
                case_id TEXT NOT NULL REFERENCES cases(case_id) ON DELETE CASCADE,
                sequence INTEGER NOT NULL,
                event TEXT NOT NULL,
                occurred_at REAL NOT NULL,
                prev_hash TEXT NOT NULL,
                event_hash TEXT NOT NULL,
                PRIMARY KEY (case_id, sequence)
            );
        """)
        columns = {row["name"] for row in self.db.execute("PRAGMA table_info(cases)")}
        if "snapshot_sha256" not in columns:
            self.db.execute("ALTER TABLE cases ADD COLUMN snapshot_sha256 TEXT")
        for row in self.db.execute("SELECT * FROM cases WHERE snapshot_sha256 IS NULL").fetchall():
            snapshot = self._snapshot_payload(row)
            self.db.execute(
                "UPDATE cases SET snapshot_sha256 = ? WHERE case_id = ?",
                (self._digest(snapshot), row["case_id"]),
            )
        self.db.commit()

    @staticmethod
    def _snapshot_payload(row_or_case) -> dict:
        if isinstance(row_or_case, sqlite3.Row):
            return {
                "case_id": row_or_case["case_id"],
                "required_documents": json.loads(row_or_case["required_documents"]),
                "received_documents": json.loads(row_or_case["received_documents"]),
                "discrepancies": json.loads(row_or_case["discrepancies"]),
                "high_risk": bool(row_or_case["high_risk"]),
                "verification_complete": bool(row_or_case["verification_complete"]),
                "updated_at": float(row_or_case["updated_at"]),
            }
        return {
            "case_id": row_or_case.case_id,
            "required_documents": sorted(row_or_case.required_documents),
            "received_documents": sorted(row_or_case.received_documents),
            "discrepancies": list(row_or_case.discrepancies),
            "high_risk": row_or_case.high_risk,
            "verification_complete": row_or_case.verification_complete,
            "updated_at": float(row_or_case.updated_at),
        }

    @staticmethod
    def _digest(event: dict) -> str:
        canonical = json.dumps(
            event, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def verify_event_chain(self, case_id: str) -> dict:
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("case_id must be non-empty")
        previous = "0" * 64
        checked = 0
        rows = self.db.execute(
            "SELECT * FROM case_events WHERE case_id = ? ORDER BY sequence", (case_id,)
        ).fetchall()
        for row in rows:
            event = {
                "case_id": case_id, "sequence": row["sequence"],
                "event": row["event"], "occurred_at": row["occurred_at"],
                "prev_hash": row["prev_hash"],
            }
            expected = self._digest(event)
            if (
                row["sequence"] != checked + 1
                or row["prev_hash"] != previous
                or not hmac.compare_digest(row["event_hash"], expected)
            ):
                return {"valid": False, "checked": checked, "first_invalid_sequence": row["sequence"]}
            previous = row["event_hash"]
            checked += 1
        return {"valid": True, "checked": checked, "first_invalid_sequence": None}

    def save_case(self, case: Case, *, now: float | None = None) -> None:
        if not isinstance(case, Case):
            raise TypeError("case must be a Case")
        timestamp = time.time() if now is None else now
        if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)) or not math.isfinite(timestamp):
            raise ValueError("now must be a finite timestamp")
        case_id = case.case_id
        stored_case = self.db.execute(
            "SELECT * FROM cases WHERE case_id = ?", (case_id,)
        ).fetchone()
        if stored_case is not None:
            expected_snapshot = self._digest(self._snapshot_payload(stored_case))
            if not isinstance(stored_case["snapshot_sha256"], str) or not hmac.compare_digest(
                stored_case["snapshot_sha256"], expected_snapshot
            ):
                raise ValueError("persisted case snapshot is invalid; refusing to overwrite")
        existing = self.db.execute(
            "SELECT sequence, event FROM case_events WHERE case_id = ? ORDER BY sequence",
            (case_id,),
        ).fetchall()
        stored_events = [row["event"] for row in existing]
        if len(case.events) < len(stored_events) or case.events[:len(stored_events)] != stored_events:
            raise ValueError("case event history does not extend the persisted prefix")
        chain = self.verify_event_chain(case_id)
        if not chain["valid"]:
            raise ValueError("persisted event chain is invalid; refusing to append")

        required = json.dumps(sorted(case.required_documents), ensure_ascii=False)
        received = json.dumps(sorted(case.received_documents), ensure_ascii=False)
        discrepancies = json.dumps(case.discrepancies, ensure_ascii=False)
        snapshot_payload = {
            "case_id": case_id,
            "required_documents": sorted(case.required_documents),
            "received_documents": sorted(case.received_documents),
            "discrepancies": list(case.discrepancies),
            "high_risk": case.high_risk,
            "verification_complete": case.verification_complete,
            "updated_at": float(timestamp),
        }
        snapshot_digest = self._digest(snapshot_payload)
        with self.db:
            self.db.execute(
                """INSERT INTO cases(case_id, required_documents, received_documents,
                   discrepancies, high_risk, verification_complete, updated_at, snapshot_sha256)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(case_id) DO UPDATE SET
                     required_documents=excluded.required_documents,
                     received_documents=excluded.received_documents,
                     discrepancies=excluded.discrepancies,
                     high_risk=excluded.high_risk,
                     verification_complete=excluded.verification_complete,
                     updated_at=excluded.updated_at,
                     snapshot_sha256=excluded.snapshot_sha256""",
                (case_id, required, received, discrepancies, int(case.high_risk),
                 int(case.verification_complete), float(timestamp), snapshot_digest),
            )
            previous_row = self.db.execute(
                "SELECT event_hash FROM case_events WHERE case_id = ? ORDER BY sequence DESC LIMIT 1",
                (case_id,),
            ).fetchone()
            previous = previous_row["event_hash"] if previous_row else "0" * 64
            for sequence, event_text in enumerate(case.events[len(stored_events):], start=len(stored_events) + 1):
                event = {
                    "case_id": case_id, "sequence": sequence, "event": event_text,
                    "occurred_at": float(timestamp), "prev_hash": previous,
                }
                digest = self._digest(event)
                self.db.execute(
                    "INSERT INTO case_events(case_id, sequence, event, occurred_at, prev_hash, event_hash) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (case_id, sequence, event_text, float(timestamp), previous, digest),
                )
                previous = digest

    def load_case(
        self,
        case_id: str,
        *,
        verification_authenticator: Callable[[str], bool] | None = None,
    ) -> Case:
        row = self.db.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,)).fetchone()
        if row is None:
            raise KeyError(case_id)
        expected_snapshot = self._digest(self._snapshot_payload(row))
        if not isinstance(row["snapshot_sha256"], str) or not hmac.compare_digest(
            row["snapshot_sha256"], expected_snapshot
        ):
            raise ValueError("case snapshot failed integrity verification")
        chain = self.verify_event_chain(case_id)
        if not chain["valid"]:
            raise ValueError("case event history failed integrity verification")
        events = [
            item["event"] for item in self.db.execute(
                "SELECT event FROM case_events WHERE case_id = ? ORDER BY sequence", (case_id,)
            )
        ]
        # Persisted verification flags are not trusted after process restart.
        # A reviewer must authenticate and re-verify the restored case.
        return Case(
            case_id=case_id,
            required_documents=set(json.loads(row["required_documents"])),
            received_documents=set(json.loads(row["received_documents"])),
            discrepancies=list(json.loads(row["discrepancies"])),
            high_risk=bool(row["high_risk"]),
            events=events,
            verification_authenticator=verification_authenticator,
        )

    def close(self) -> None:
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
