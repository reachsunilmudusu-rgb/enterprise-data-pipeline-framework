from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any

from .exceptions import MetadataStoreError
from .ingestion import IngestionResult
from .quality_engine import QualityReport
from .transformation import TransformationResult
from .validation import ValidationReport


class MetadataStore:
    def __init__(self, db_path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(db_path)
        self._init_db()

    def _init_db(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                run_id          TEXT PRIMARY KEY,
                pipeline_name   TEXT,
                source_path     TEXT,
                source_name     TEXT,
                status          TEXT,
                started_at      TEXT,
                completed_at    TEXT,
                row_count_in    INTEGER,
                row_count_out   INTEGER,
                health_score    REAL,
                summary_json    TEXT
            );

            CREATE TABLE IF NOT EXISTS ingestion_results (
                run_id          TEXT PRIMARY KEY,
                source_path     TEXT,
                source_name     TEXT,
                row_count       INTEGER,
                column_count    INTEGER,
                columns_json    TEXT,
                dtypes_json     TEXT,
                checksum        TEXT,
                ingested_at     TEXT
            );

            CREATE TABLE IF NOT EXISTS validation_results (
                run_id              TEXT PRIMARY KEY,
                is_valid            INTEGER,
                schema_score        REAL,
                missing_columns     TEXT,
                null_rate_violations TEXT,
                row_count           INTEGER
            );

            CREATE TABLE IF NOT EXISTS transformation_results (
                run_id          TEXT PRIMARY KEY,
                rules_applied   TEXT,
                rows_before     INTEGER,
                rows_after      INTEGER,
                rows_dropped    INTEGER,
                columns_added   TEXT,
                columns_renamed TEXT
            );

            CREATE TABLE IF NOT EXISTS quality_results (
                run_id                  TEXT PRIMARY KEY,
                completeness_score      REAL,
                uniqueness_score        REAL,
                validity_score          REAL,
                overall_quality_score   REAL,
                duplicate_row_count     INTEGER,
                passes_thresholds       INTEGER,
                issues_json             TEXT
            );
            """
        )
        self._conn.commit()

    # ── save methods ──────────────────────────────────────────────────────────

    def save_ingestion(self, run_id: str, result: IngestionResult) -> None:
        try:
            self._conn.execute(
                "INSERT OR REPLACE INTO ingestion_results VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    run_id,
                    result.source_path,
                    result.source_name,
                    result.row_count,
                    result.column_count,
                    json.dumps(result.columns),
                    json.dumps(result.inferred_dtypes),
                    result.checksum,
                    result.ingested_at.isoformat(),
                ),
            )
            self._conn.commit()
        except sqlite3.Error as exc:
            raise MetadataStoreError(f"save_ingestion failed: {exc}") from exc

    def save_validation(self, run_id: str, result: ValidationReport) -> None:
        try:
            self._conn.execute(
                "INSERT OR REPLACE INTO validation_results VALUES (?,?,?,?,?,?)",
                (
                    run_id,
                    int(result.is_valid),
                    result.schema_score,
                    json.dumps(result.missing_columns),
                    json.dumps(result.null_rate_violations),
                    result.row_count,
                ),
            )
            self._conn.commit()
        except sqlite3.Error as exc:
            raise MetadataStoreError(f"save_validation failed: {exc}") from exc

    def save_transformation(self, run_id: str, result: TransformationResult) -> None:
        try:
            self._conn.execute(
                "INSERT OR REPLACE INTO transformation_results VALUES (?,?,?,?,?,?,?)",
                (
                    run_id,
                    json.dumps(result.rules_applied),
                    result.rows_before,
                    result.rows_after,
                    result.rows_dropped,
                    json.dumps(result.columns_added),
                    json.dumps(result.columns_renamed),
                ),
            )
            self._conn.commit()
        except sqlite3.Error as exc:
            raise MetadataStoreError(f"save_transformation failed: {exc}") from exc

    def save_quality(self, run_id: str, result: QualityReport) -> None:
        try:
            self._conn.execute(
                "INSERT OR REPLACE INTO quality_results VALUES (?,?,?,?,?,?,?,?)",
                (
                    run_id,
                    result.completeness_score,
                    result.uniqueness_score,
                    result.validity_score,
                    result.overall_quality_score,
                    result.duplicate_row_count,
                    int(result.passes_thresholds),
                    json.dumps(result.issues),
                ),
            )
            self._conn.commit()
        except sqlite3.Error as exc:
            raise MetadataStoreError(f"save_quality failed: {exc}") from exc

    def save_run(
        self,
        run_id: str,
        pipeline_name: str,
        source_path: str,
        source_name: str,
        status: str,
        started_at: datetime,
        completed_at: datetime,
        row_count_in: int,
        row_count_out: int,
        health_score: float,
        summary: dict[str, Any],
    ) -> None:
        try:
            self._conn.execute(
                "INSERT OR REPLACE INTO pipeline_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    run_id,
                    pipeline_name,
                    source_path,
                    source_name,
                    status,
                    started_at.isoformat(),
                    completed_at.isoformat(),
                    row_count_in,
                    row_count_out,
                    health_score,
                    json.dumps(summary),
                ),
            )
            self._conn.commit()
        except sqlite3.Error as exc:
            raise MetadataStoreError(f"save_run failed: {exc}") from exc

    # ── query methods ─────────────────────────────────────────────────────────

    def list_runs(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT run_id, pipeline_name, status, started_at, health_score "
            "FROM pipeline_runs ORDER BY started_at DESC"
        ).fetchall()
        return [
            {
                "run_id": r[0],
                "pipeline_name": r[1],
                "status": r[2],
                "started_at": r[3],
                "health_score": r[4],
            }
            for r in rows
        ]

    def get_quality_result(self, run_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM quality_results WHERE run_id = ?", (run_id,)
        ).fetchone()
        if row is None:
            return None
        return {
            "run_id": row[0],
            "completeness_score": row[1],
            "uniqueness_score": row[2],
            "validity_score": row[3],
            "overall_quality_score": row[4],
            "duplicate_row_count": row[5],
            "passes_thresholds": bool(row[6]),
            "issues": json.loads(row[7]),
        }

    def get_ingestion_result(self, run_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM ingestion_results WHERE run_id = ?", (run_id,)
        ).fetchone()
        if row is None:
            return None
        return {
            "run_id": row[0],
            "source_path": row[1],
            "source_name": row[2],
            "row_count": row[3],
            "column_count": row[4],
            "columns": json.loads(row[5]),
            "inferred_dtypes": json.loads(row[6]),
            "checksum": row[7],
            "ingested_at": row[8],
        }
