from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime

from .exceptions import LineageError


@dataclass
class LineageRecord:
    lineage_id: str
    pipeline_name: str
    run_id: str
    source_path: str
    source_checksum: str
    source_row_count: int
    source_columns: list[str]
    output_row_count: int
    output_columns: list[str]
    transformations_applied: list[str]
    created_at: datetime


class LineageTracker:
    def __init__(self, db_path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(db_path)
        self._init_db()

    def _init_db(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS lineage_records (
                lineage_id            TEXT PRIMARY KEY,
                pipeline_name         TEXT NOT NULL,
                run_id                TEXT NOT NULL,
                source_path           TEXT NOT NULL,
                source_checksum       TEXT,
                source_row_count      INTEGER,
                source_columns        TEXT,
                output_row_count      INTEGER,
                output_columns        TEXT,
                transformations_applied TEXT,
                created_at            TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def create_record(
        self,
        pipeline_name: str,
        run_id: str,
        source_path: str,
        source_checksum: str,
        source_row_count: int,
        source_columns: list[str],
        output_row_count: int,
        output_columns: list[str],
        transformations_applied: list[str],
    ) -> LineageRecord:
        record = LineageRecord(
            lineage_id=str(uuid.uuid4()),
            pipeline_name=pipeline_name,
            run_id=run_id,
            source_path=source_path,
            source_checksum=source_checksum,
            source_row_count=source_row_count,
            source_columns=source_columns,
            output_row_count=output_row_count,
            output_columns=output_columns,
            transformations_applied=transformations_applied,
            created_at=datetime.utcnow(),
        )
        try:
            self._conn.execute(
                "INSERT INTO lineage_records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    record.lineage_id,
                    record.pipeline_name,
                    record.run_id,
                    record.source_path,
                    record.source_checksum,
                    record.source_row_count,
                    json.dumps(record.source_columns),
                    record.output_row_count,
                    json.dumps(record.output_columns),
                    json.dumps(record.transformations_applied),
                    record.created_at.isoformat(),
                ),
            )
            self._conn.commit()
        except sqlite3.Error as exc:
            raise LineageError(f"Failed to persist lineage record: {exc}") from exc
        return record

    def get(self, run_id: str) -> LineageRecord | None:
        row = self._conn.execute(
            "SELECT * FROM lineage_records WHERE run_id = ?", (run_id,)
        ).fetchone()
        return _row_to_record(row) if row else None

    def list_records(self) -> list[LineageRecord]:
        rows = self._conn.execute(
            "SELECT * FROM lineage_records ORDER BY created_at DESC"
        ).fetchall()
        return [_row_to_record(r) for r in rows]


def _row_to_record(row: tuple) -> LineageRecord:
    return LineageRecord(
        lineage_id=row[0],
        pipeline_name=row[1],
        run_id=row[2],
        source_path=row[3],
        source_checksum=row[4],
        source_row_count=row[5],
        source_columns=json.loads(row[6]),
        output_row_count=row[7],
        output_columns=json.loads(row[8]),
        transformations_applied=json.loads(row[9]),
        created_at=datetime.fromisoformat(row[10]),
    )
