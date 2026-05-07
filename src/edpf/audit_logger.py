from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime

from .exceptions import AuditLogError


@dataclass
class AuditEvent:
    event_id: str
    run_id: str
    timestamp: datetime
    stage: str
    action: str
    status: str  # success | warning | failure
    detail: str


class AuditLogger:
    def __init__(self, db_path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(db_path)
        self._init_db()

    def _init_db(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_events (
                event_id  TEXT PRIMARY KEY,
                run_id    TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                stage     TEXT NOT NULL,
                action    TEXT NOT NULL,
                status    TEXT NOT NULL,
                detail    TEXT
            )
            """
        )
        self._conn.commit()

    def log(
        self,
        run_id: str,
        stage: str,
        action: str,
        status: str = "success",
        detail: str = "",
    ) -> AuditEvent:
        event = AuditEvent(
            event_id=str(uuid.uuid4()),
            run_id=run_id,
            timestamp=datetime.utcnow(),
            stage=stage,
            action=action,
            status=status,
            detail=detail,
        )
        try:
            self._conn.execute(
                "INSERT INTO audit_events VALUES (?,?,?,?,?,?,?)",
                (
                    event.event_id,
                    event.run_id,
                    event.timestamp.isoformat(),
                    event.stage,
                    event.action,
                    event.status,
                    event.detail,
                ),
            )
            self._conn.commit()
        except sqlite3.Error as exc:
            raise AuditLogError(f"Failed to log audit event: {exc}") from exc
        return event

    def get_events(self, run_id: str | None = None) -> list[AuditEvent]:
        if run_id:
            rows = self._conn.execute(
                "SELECT * FROM audit_events WHERE run_id = ? ORDER BY timestamp",
                (run_id,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM audit_events ORDER BY timestamp"
            ).fetchall()
        return [_row_to_event(r) for r in rows]

    def event_count(self, run_id: str | None = None) -> int:
        return len(self.get_events(run_id))


def _row_to_event(row: tuple) -> AuditEvent:
    return AuditEvent(
        event_id=row[0],
        run_id=row[1],
        timestamp=datetime.fromisoformat(row[2]),
        stage=row[3],
        action=row[4],
        status=row[5],
        detail=row[6] or "",
    )
