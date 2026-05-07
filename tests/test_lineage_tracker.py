"""Tests for edpf.lineage_tracker module."""

from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from edpf.lineage_tracker import LineageRecord, LineageTracker


def _create(tracker: LineageTracker, run_id: str = "run-001") -> LineageRecord:
    return tracker.create_record(
        pipeline_name="test_pipeline",
        run_id=run_id,
        source_path="/data/input.csv",
        source_checksum="abc123",
        source_row_count=20,
        source_columns=["id", "name", "age"],
        output_row_count=18,
        output_columns=["id", "full_name", "age"],
        transformations_applied=["rename", "filter"],
    )


class TestCreateRecord:
    def test_create_returns_lineage_record(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        record = _create(tracker)
        assert isinstance(record, LineageRecord)

    def test_lineage_id_is_valid_uuid(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        record = _create(tracker)
        parsed = uuid.UUID(record.lineage_id)
        assert str(parsed) == record.lineage_id

    def test_created_at_is_datetime(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        record = _create(tracker)
        assert isinstance(record.created_at, datetime)

    def test_source_checksum_preserved(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        record = _create(tracker)
        assert record.source_checksum == "abc123"

    def test_column_lists_preserved(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        record = _create(tracker)
        assert record.source_columns == ["id", "name", "age"]
        assert record.output_columns == ["id", "full_name", "age"]

    def test_transformations_preserved(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        record = _create(tracker)
        assert "rename" in record.transformations_applied
        assert "filter" in record.transformations_applied


class TestGetRecord:
    def test_get_by_run_id_returns_record(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        _create(tracker, run_id="run-abc")
        retrieved = tracker.get("run-abc")
        assert retrieved is not None
        assert retrieved.run_id == "run-abc"

    def test_get_nonexistent_run_id_returns_none(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        assert tracker.get("does-not-exist") is None

    def test_get_pipeline_name_preserved(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        _create(tracker, run_id="run-x")
        retrieved = tracker.get("run-x")
        assert retrieved.pipeline_name == "test_pipeline"

    def test_get_row_counts_preserved(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        _create(tracker, run_id="run-counts")
        retrieved = tracker.get("run-counts")
        assert retrieved.source_row_count == 20
        assert retrieved.output_row_count == 18


class TestListRecords:
    def test_list_returns_all_records(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        _create(tracker, run_id="r1")
        _create(tracker, run_id="r2")
        _create(tracker, run_id="r3")
        records = tracker.list_records()
        assert len(records) == 3

    def test_empty_tracker_returns_empty_list(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        assert tracker.list_records() == []

    def test_multiple_records_unique_lineage_ids(self, tmp_db):
        tracker = LineageTracker(tmp_db)
        r1 = _create(tracker, run_id="r1")
        r2 = _create(tracker, run_id="r2")
        assert r1.lineage_id != r2.lineage_id
